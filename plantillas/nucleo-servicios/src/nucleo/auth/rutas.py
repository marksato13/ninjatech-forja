"""Entrada con clave + MFA obligatoria, activación de cuenta y salida.

Decisión de Mark (19 dic 2026): MFA obligatoria también para usuarios cliente.
La clave sola nunca entrega un token de acceso: entrega un token de
preautenticación que solo sirve para inscribir o verificar el segundo factor.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select, update

from nucleo.auditoria.bitacora import registrar_evento
from nucleo.auth import seguridad
from nucleo.auth.guardia import NO_AUTENTICADO, Identidad, identidad
from nucleo.comun.peticion import datos_de_peticion
from nucleo.config import configuracion
from nucleo.db import transaccion
from nucleo.modelos import Membresia, Organizacion, SesionUsuario, Usuario

router = APIRouter(prefix="/auth", tags=["autenticación"])
_portador = HTTPBearer(auto_error=False)

CREDENCIALES_INCORRECTAS = HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o clave incorrectos")


class Entrada(BaseModel):
    correo: EmailStr
    clave: str = Field(min_length=1, max_length=128)


class RespuestaEntrada(BaseModel):
    paso: str  # "inscribir_mfa" o "verificar_mfa"
    token_preautenticacion: str


class Inscripcion(BaseModel):
    secreto: str
    uri: str


class CodigoMfa(BaseModel):
    codigo: str = Field(pattern=r"^[0-9]{6}$")


class TokenAcceso(BaseModel):
    token_acceso: str
    tipo: str = "bearer"
    expira_en_segundos: int


class Activacion(BaseModel):
    token: str = Field(min_length=20, max_length=100)
    clave: str = Field(min_length=seguridad.LARGO_MINIMO_CLAVE, max_length=128)


class MembresiaPropia(BaseModel):
    organizacion_id: UUID
    razon_social: str
    rol: str


class Yo(BaseModel):
    id: UUID
    correo: str
    nombre: str
    rol_plataforma: str | None
    membresias: list[MembresiaPropia]


def _usuario_preautenticado(credenciales: HTTPAuthorizationCredentials | None = Depends(_portador)) -> UUID:
    datos = seguridad.leer_token(credenciales.credentials, "preauth") if credenciales else None
    if datos is None:
        raise NO_AUTENTICADO
    return UUID(datos["sub"])


@router.post("/entrar", response_model=RespuestaEntrada)
def entrar(datos: Entrada, request: Request) -> RespuestaEntrada:
    peticion = datos_de_peticion(request)
    with transaccion() as db:
        usuario = db.scalar(select(Usuario).where(func.lower(Usuario.correo) == datos.correo.lower()))
    # Mismo mensaje y mismo costo para correo inexistente, clave mala o cuenta no activa.
    clave_ok = seguridad.verificar_clave(usuario.clave_hash if usuario else None, datos.clave)
    if usuario is None or not clave_ok or usuario.estado != "activo":
        registrar_evento("entrada_clave", "fallido", peticion, usuario_id=usuario.id if usuario else None)
        raise CREDENCIALES_INCORRECTAS
    registrar_evento("entrada_clave", "exitoso", peticion, usuario_id=usuario.id, detalle={"factor": "clave"})
    mfa_confirmada = usuario.mfa_secreto_cifrado is not None and usuario.mfa_ultimo_paso is not None
    return RespuestaEntrada(
        paso="verificar_mfa" if mfa_confirmada else "inscribir_mfa",
        token_preautenticacion=seguridad.token_de_preautenticacion(usuario.id),
    )


@router.post("/mfa/inscribir", response_model=Inscripcion)
def inscribir_mfa(request: Request, usuario_id: UUID = Depends(_usuario_preautenticado)) -> Inscripcion:
    with transaccion(usuario=usuario_id) as db:
        usuario = db.get(Usuario, usuario_id, with_for_update=True)
        if usuario is None or usuario.estado != "activo":
            raise NO_AUTENTICADO
        if usuario.mfa_ultimo_paso is not None:
            # Ya confirmada. Cambiar de factor pide reautenticación completa (rebanada 2).
            raise HTTPException(status.HTTP_409_CONFLICT, "La MFA ya está inscrita")
        secreto = seguridad.nuevo_secreto_mfa()
        usuario.mfa_secreto_cifrado = seguridad.cifrar_secreto(secreto)
        correo = usuario.correo
    registrar_evento("mfa_inscripcion_iniciada", "exitoso", datos_de_peticion(request), usuario_id=usuario_id)
    return Inscripcion(secreto=secreto, uri=seguridad.uri_de_inscripcion(secreto, correo))


@router.post("/mfa/verificar", response_model=TokenAcceso)
def verificar_mfa(
    datos: CodigoMfa, request: Request, usuario_id: UUID = Depends(_usuario_preautenticado)
) -> TokenAcceso:
    peticion = datos_de_peticion(request)
    cfg = configuracion()
    with transaccion(usuario=usuario_id) as db:
        usuario = db.get(Usuario, usuario_id, with_for_update=True)
        if usuario is None or usuario.estado != "activo" or usuario.mfa_secreto_cifrado is None:
            raise NO_AUTENTICADO
        secreto = seguridad.descifrar_secreto(usuario.mfa_secreto_cifrado)
        paso = seguridad.verificar_codigo_mfa(secreto, datos.codigo, usuario.mfa_ultimo_paso)
        if paso is not None:
            usuario.mfa_ultimo_paso = paso
            sesion = SesionUsuario(
                usuario_id=usuario_id,
                vence_en=datetime.now(UTC) + timedelta(hours=cfg.sesion_horas_maximas),
            )
            db.add(sesion)
            db.flush()
            sesion_id = sesion.id
    if paso is None:
        registrar_evento("entrada_mfa", "fallido", peticion, usuario_id=usuario_id, detalle={"factor": "totp"})
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Código incorrecto")
    registrar_evento("entrada_mfa", "exitoso", peticion, usuario_id=usuario_id, detalle={"factor": "totp"})
    return TokenAcceso(
        token_acceso=seguridad.token_de_acceso(usuario_id, sesion_id),
        expira_en_segundos=cfg.jwt_minutos_acceso * 60,
    )


@router.post("/salir", status_code=status.HTTP_204_NO_CONTENT)
def salir(ident: Identidad = Depends(identidad)) -> None:
    with transaccion(usuario=ident.usuario_id) as db:
        db.execute(
            update(SesionUsuario)
            .where(SesionUsuario.id == ident.sesion_id, SesionUsuario.revocada_en.is_(None))
            .values(revocada_en=func.now())
        )
    registrar_evento("salida", "exitoso", ident.peticion, usuario_id=ident.usuario_id)


@router.post("/activar", status_code=status.HTTP_204_NO_CONTENT)
def activar(datos: Activacion, request: Request) -> None:
    """El invitado fija su propia clave. Quien invitó nunca la elige ni la ve (V6.4.6)."""
    peticion = datos_de_peticion(request)
    with transaccion() as db:
        usuario = db.scalar(
            select(Usuario).where(Usuario.activacion_hash == seguridad.hash_de_token(datos.token)).with_for_update()
        )
        vigente = (
            usuario is not None
            and usuario.estado == "pendiente"
            and usuario.activacion_vence_en is not None
            and usuario.activacion_vence_en > datetime.now(UTC)
        )
        if vigente:
            usuario.clave_hash = seguridad.hashear_clave(datos.clave)
            usuario.estado = "activo"
            usuario.activacion_hash = None
            usuario.activacion_vence_en = None
    if not vigente:
        registrar_evento("activacion", "fallido", peticion)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Enlace de activación inválido o vencido")
    registrar_evento("activacion", "exitoso", peticion, usuario_id=usuario.id)


@router.get("/yo", response_model=Yo)
def yo(ident: Identidad = Depends(identidad)) -> Yo:
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id)
        filas = db.execute(
            select(Membresia.organization_id, Organizacion.razon_social, Membresia.rol)
            .join(Organizacion, Organizacion.id == Membresia.organization_id)
            .where(Membresia.usuario_id == ident.usuario_id, Membresia.estado == "activa")
            .order_by(Organizacion.razon_social)
        ).all()
    return Yo(
        id=usuario.id,
        correo=usuario.correo,
        nombre=usuario.nombre,
        rol_plataforma=usuario.rol_plataforma,
        membresias=[MembresiaPropia(organizacion_id=o, razon_social=r, rol=rol) for o, r, rol in filas],
    )
