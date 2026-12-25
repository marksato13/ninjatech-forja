"""Entrada única con OpenID Connect: el directorio de la empresa dice quién es cada persona.

Código de autorización con PKCE, `state` y `nonce`. Aquí no se guarda ninguna clave.
Quien sale del directorio ya no puede entrar. Su sesión abierta muere, como mucho, al
cumplirse NUCLEO_SESION_HORAS_MAXIMAS, o al instante si se le quita el acceso.
"""

import base64
import hashlib
import json
import secrets
import time
from functools import lru_cache
from threading import Lock
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, HTTPException, Request, status
from nucleo.auditoria.bitacora import registrar_evento
from nucleo.auth.rutas import TokenAcceso
from nucleo.auth.servicio import abrir_sesion, ahora
from nucleo.comun.entrada import Entrada
from nucleo.comun.peticion import DatosPeticion, datos_de_peticion
from nucleo.config import configuracion as configuracion_nucleo
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, RegistroAuditoria, SesionUsuario, Usuario
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from intranet.config import configuracion, exigir_https
from intranet.modelos import IdentidadExterna

router = APIRouter(prefix="/sso", tags=["entrada única"])

MINUTOS_PARA_VOLVER = 10
SEGUNDOS_DE_CONFIRMACION = 5 * 60
ALGORITMOS = ["RS256", "PS256", "ES256"]
GOOGLE = "https://accounts.google.com"

SIN_DIRECTORIO = HTTPException(
    status.HTTP_503_SERVICE_UNAVAILABLE, "El directorio de la empresa no responde. Vuelva a intentarlo en unos minutos."
)
INTENTO_VENCIDO = HTTPException(status.HTTP_400_BAD_REQUEST, "La entrada tardó demasiado. Empiece de nuevo.")
SIN_ACCESO = HTTPException(status.HTTP_403_FORBIDDEN, "Esa cuenta no tiene acceso a la intranet.")


class Rechazo(Exception):
    """La cuenta no se acepta. El motivo va a la bitácora, no a la persona."""


@lru_cache
def abrir_http() -> httpx.Client:
    """Uno para todo el proceso: crearlo carga los certificados y toma tiempo.

    Sin redirecciones: el directorio responde donde dijo o no se le cree.
    """
    return httpx.Client(timeout=10, follow_redirects=False)


# ---- Lo que publica el directorio ------------------------------------------


class Directorio:
    """Direcciones y llaves públicas del emisor, en memoria durante una hora."""

    VIGENCIA = 3600
    ENTRE_RECARGAS = 60

    def __init__(self) -> None:
        self._candado = Lock()
        self._datos: dict[str, Any] = {}
        self._llaves: dict[str, jwt.PyJWK] = {}
        self._cargado = float("-inf")

    def _cargar(self) -> None:
        emisor = configuracion().sso_emisor
        try:
            http = abrir_http()
            datos = http.get(emisor.rstrip("/") + "/.well-known/openid-configuration").raise_for_status().json()
            if datos["issuer"] != emisor:
                raise ValueError("El emisor publicado no es el configurado")
            for campo in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
                exigir_https(datos[campo])
            llaves = jwt.PyJWKSet.from_dict(http.get(datos["jwks_uri"]).raise_for_status().json())
        except (httpx.HTTPError, ValueError, KeyError, jwt.PyJWTError) as error:
            raise SIN_DIRECTORIO from error
        self._datos, self._cargado = datos, time.monotonic()
        self._llaves = {llave.key_id: llave for llave in llaves.keys if llave.key_id}

    def direccion(self, campo: str) -> str:
        with self._candado:
            if time.monotonic() - self._cargado > self.VIGENCIA:
                self._cargar()
            return self._datos[campo]

    def llave(self, kid: str | None) -> jwt.PyJWK:
        with self._candado:
            antiguedad = time.monotonic() - self._cargado
            # Una llave desconocida puede ser nueva. Como mucho una recarga por minuto:
            # si no, tokens inventados harían que consultemos sin parar.
            if antiguedad > self.VIGENCIA or (kid not in self._llaves and antiguedad > self.ENTRE_RECARGAS):
                self._cargar()
            if kid is None or kid not in self._llaves:
                raise Rechazo("llave_desconocida")
            return self._llaves[kid]


directorio = Directorio()


# ---- Ida y vuelta ------------------------------------------------------------


class Inicio(Entrada):
    # Para una operación sensible: el directorio debe pedir la clave otra vez.
    confirmar: bool = False


class Partida(BaseModel):
    url: str
    # Cifrado. La web lo guarda en una cookie y lo devuelve al volver: ata la respuesta a este navegador.
    intento: str


class Regreso(Entrada):
    intento: str = Field(min_length=20, max_length=2000)
    state: str = Field(min_length=20, max_length=200)
    code: str = Field(min_length=1, max_length=4000)


def _cifra() -> Fernet:
    return Fernet(configuracion_nucleo().clave_cifrado_mfa.get_secret_value().encode())


@router.post("/iniciar", response_model=Partida)
def iniciar(datos: Inicio) -> Partida:
    cfg = configuracion()
    intento = {
        "uso": "sso",
        "state": secrets.token_urlsafe(32),
        "nonce": secrets.token_urlsafe(32),
        "verificador": secrets.token_urlsafe(64),
        "confirmar": datos.confirmar,
    }
    reto = base64.urlsafe_b64encode(hashlib.sha256(intento["verificador"].encode()).digest()).rstrip(b"=").decode()
    consulta = {
        "response_type": "code",
        "client_id": cfg.sso_cliente_id,
        "redirect_uri": cfg.sso_url_de_vuelta,
        "scope": "openid email profile",
        "state": intento["state"],
        "nonce": intento["nonce"],
        "code_challenge": reto,
        "code_challenge_method": "S256",
    }
    es_google = cfg.sso_emisor == GOOGLE
    if es_google:  # solo manda `auth_time` si se le pide así
        consulta["claims"] = json.dumps({"id_token": {"auth_time": {"essential": True}}})
    if datos.confirmar:
        consulta |= {"prompt": "select_account"} if es_google else {"prompt": "login", "max_age": "0"}
    direccion = directorio.direccion("authorization_endpoint")
    union = "&" if "?" in direccion else "?"
    return Partida(
        url=f"{direccion}{union}{urlencode(consulta)}", intento=_cifra().encrypt(json.dumps(intento).encode()).decode()
    )


@router.post("/completar", response_model=TokenAcceso)
def completar(datos: Regreso, request: Request) -> TokenAcceso:
    peticion = datos_de_peticion(request)
    try:
        intento = json.loads(_cifra().decrypt(datos.intento.encode(), ttl=MINUTOS_PARA_VOLVER * 60))
    except (InvalidToken, ValueError):
        raise INTENTO_VENCIDO from None
    if intento.get("uso") != "sso" or not secrets.compare_digest(intento["state"], datos.state):
        registrar_evento("entrada_sso", "negado", peticion, detalle={"motivo": "state"})
        raise INTENTO_VENCIDO
    try:
        persona = _validar(_canjear(datos.code, intento["verificador"]), intento["nonce"])
        confirmada = _confirmada(persona, pedida=intento["confirmar"])
        usuario_id, acceso, refresco = _entrar(persona, confirmada, peticion)
    except Rechazo as motivo:
        registrar_evento("entrada_sso", "negado", peticion, detalle={"motivo": str(motivo)})
        raise SIN_ACCESO from None
    registrar_evento("entrada_sso", "exitoso", peticion, usuario_id=usuario_id, detalle={"confirmada": confirmada})
    return TokenAcceso(
        token_acceso=acceso, token_refresco=refresco, expira_en_segundos=configuracion_nucleo().jwt_minutos_acceso * 60
    )


def _canjear(codigo: str, verificador: str) -> str:
    cfg = configuracion()
    try:
        r = abrir_http().post(
            directorio.direccion("token_endpoint"),
            data={
                "grant_type": "authorization_code",
                "code": codigo,
                "redirect_uri": cfg.sso_url_de_vuelta,
                "client_id": cfg.sso_cliente_id,
                "client_secret": cfg.sso_cliente_secreto.get_secret_value(),
                "code_verifier": verificador,
            },
        )
        if r.status_code >= 500:
            raise SIN_DIRECTORIO
        if r.status_code != 200:
            raise Rechazo("codigo_rechazado")
        return r.json()["id_token"]
    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise SIN_DIRECTORIO from error


def _validar(id_token: str, nonce: str) -> dict[str, Any]:
    cfg = configuracion()
    try:
        llave = directorio.llave(jwt.get_unverified_header(id_token).get("kid"))
        datos = jwt.decode(
            id_token,
            llave,
            algorithms=ALGORITMOS,
            audience=cfg.sso_cliente_id,
            issuer=cfg.sso_emisor,
            leeway=60,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError:
        raise Rechazo("token_invalido") from None
    if datos.get("azp", cfg.sso_cliente_id) != cfg.sso_cliente_id:
        raise Rechazo("token_para_otro")
    if not secrets.compare_digest(str(datos.get("nonce", "")), nonce):
        raise Rechazo("nonce")
    return datos


def _confirmada(datos: dict[str, Any], *, pedida: bool) -> bool:
    """¿Acaba de identificarse ante el directorio? Es lo que abre las operaciones sensibles."""
    momento = datos.get("auth_time")
    if isinstance(momento, int) and time.time() - momento < SEGUNDOS_DE_CONFIRMACION:
        return True
    return pedida and configuracion().sso_aceptar_sin_repetir_clave


def _correo_de_la_empresa(datos: dict[str, Any]) -> str:
    cfg = configuracion()
    correo = str(datos.get("email") or "").strip().lower()
    # Sin esto, un invitado con el correo de la gerencia en su perfil se quedaría con esa cuenta.
    # Microsoft no manda `email_verified`: su equivalente es `xms_edov`, que llega como `true` o "1".
    if datos.get("email_verified") is not True and str(datos.get("xms_edov")).lower() not in ("1", "true"):
        raise Rechazo("correo_sin_verificar")
    if correo.rpartition("@")[2] not in cfg.dominios or correo.startswith("@"):
        raise Rechazo("dominio")
    # En Google cualquiera puede tener una cuenta personal con el correo del trabajo.
    # Solo `hd` dice que la administra la empresa.
    if cfg.sso_emisor == GOOGLE and str(datos.get("hd", "")).lower() not in cfg.dominios:
        raise Rechazo("cuenta_personal")
    return correo


def _entrar(datos: dict[str, Any], confirmada: bool, peticion: DatosPeticion) -> tuple:
    org = configuracion().organizacion_id
    correo = _correo_de_la_empresa(datos)
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        # Dos primeras entradas a la vez de la misma persona: la segunda espera.
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:c, 0))"), {"c": f"sso:{correo}"})
        usuario = _usuario(db, str(datos["sub"]), correo, str(datos.get("name") or correo)[:200])
        membresia = db.scalar(
            select(Membresia).where(Membresia.organization_id == org, Membresia.usuario_id == usuario.id)
        )
        if membresia is None:
            membresia = Membresia(organization_id=org, usuario_id=usuario.id, rol="usuario", estado="activa")
            db.add(membresia)
            db.flush()
            db.add(
                RegistroAuditoria(
                    organization_id=org,
                    actor_id=usuario.id,
                    accion="persona.primera_entrada",
                    entidad="membresia",
                    entidad_id=membresia.id,
                    despues={"rol": membresia.rol},
                    peticion_id=peticion.peticion_id,
                    ip=peticion.ip,
                )
            )
        if membresia.estado != "activa" or membresia.rol not in ("admin", "usuario"):
            raise Rechazo("acceso_retirado")
        sesion_id, acceso, refresco = abrir_sesion(db, usuario.id)
        if confirmada:
            db.get(SesionUsuario, sesion_id).reautenticada_en = ahora()
        return usuario.id, acceso, refresco


def _usuario(db: Session, sujeto: str, correo: str, nombre: str) -> Usuario:
    """La cuenta se reconoce por `sub`. El correo solo sirve para enlazarla la primera vez."""
    emisor = configuracion().sso_emisor
    usuario = db.scalar(
        select(Usuario)
        .join(IdentidadExterna, IdentidadExterna.usuario_id == Usuario.id)
        .where(IdentidadExterna.emisor == emisor, IdentidadExterna.sujeto == sujeto)
    )
    if usuario is None:
        usuario = db.scalar(select(Usuario).where(func.lower(Usuario.correo) == correo))
        if usuario is None:
            usuario = Usuario(correo=correo, nombre=nombre, estado="activo")
            db.add(usuario)
            db.flush()
        elif db.scalar(
            select(IdentidadExterna.id).where(
                IdentidadExterna.emisor == emisor, IdentidadExterna.usuario_id == usuario.id
            )
        ):
            # El correo se reasignó a otra persona: no hereda la cuenta de la anterior.
            raise Rechazo("correo_de_otra_cuenta")
        db.add(IdentidadExterna(usuario_id=usuario.id, emisor=emisor, sujeto=sujeto))
        if usuario.estado == "pendiente":  # la dio de alta un administrador antes de su primera entrada
            usuario.estado, usuario.activacion_hash, usuario.activacion_vence_en = "activo", None, None
        db.flush()
    if usuario.estado != "activo":
        raise Rechazo("cuenta_desactivada")
    return usuario
