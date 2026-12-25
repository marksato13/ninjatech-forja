"""Rebanada 2: refresco con rotación, reautenticación, sesiones propias y cambio de factores.

Tiempos de sesión (V7.1.1, V7.3.1, V7.3.2), todos configurables:

| Qué | Por defecto | Variable |
|---|---|---|
| Token de acceso | 15 min | NUCLEO_JWT_MINUTOS_ACCESO |
| Inactividad sin refrescar | 60 min | NUCLEO_SESION_MINUTOS_INACTIVIDAD |
| Duración absoluta de la sesión | 12 h | NUCLEO_SESION_HORAS_MAXIMAS |
| Ventana tras reautenticarse | 5 min | NUCLEO_REAUTENTICACION_MINUTOS |
| Intentos antes del freno | 5 | NUCLEO_INTENTOS_MAXIMOS |
| Freno | 15 min | NUCLEO_MINUTOS_DE_BLOQUEO |

Sesiones simultáneas por cuenta (V7.1.2): sin límite; cada persona las ve y las cierra.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from nucleo.auditoria.bitacora import registrar_evento
from nucleo.auth import seguridad
from nucleo.auth.guardia import (
    NO_AUTENTICADO,
    NO_ENCONTRADO,
    REAUTENTICACION_REQUERIDA,
    Identidad,
    identidad,
    reautenticacion_vigente,
)
from nucleo.auth.rutas import DEMASIADOS_INTENTOS, CodigoMfa, Inscripcion, TokenAcceso
from nucleo.auth.servicio import (
    ahora,
    anotar_exito,
    anotar_fallo,
    bloqueado,
    cerrar_sesiones,
    nuevo_token_de_refresco,
    sesion_vigente,
    verificar_codigo_y_anotar,
)
from nucleo.comun.peticion import datos_de_peticion
from nucleo.config import configuracion
from nucleo.db import transaccion
from nucleo.modelos import SesionUsuario, TokenRefresco, Usuario

router = APIRouter(prefix="/auth", tags=["sesión"])
# Solo existe si la aplicación maneja claves propias. Con entrada única no se publica.
con_clave = APIRouter(prefix="/auth", tags=["clave propia"])


class Refresco(BaseModel):
    token_refresco: str = Field(min_length=20, max_length=100)


class Reautenticacion(BaseModel):
    clave: str = Field(min_length=1, max_length=128)
    codigo: str = Field(pattern=r"^[0-9]{6}$")


class SesionPropia(BaseModel):
    id: UUID
    creada_en: datetime
    ultima_actividad: datetime
    vence_en: datetime
    actual: bool


class CambioDeClave(BaseModel):
    clave_nueva: str = Field(min_length=seguridad.LARGO_MINIMO_CLAVE, max_length=128)
    cerrar_otras_sesiones: bool = True


class ConfirmarCambioMfa(CodigoMfa):
    cerrar_otras_sesiones: bool = True


def _exigir_reautenticacion(ident: Identidad, operacion: str) -> None:
    if not reautenticacion_vigente(ident.reautenticada_en):
        registrar_evento(
            "reautenticacion_requerida",
            "negado",
            ident.peticion,
            usuario_id=ident.usuario_id,
            detalle={"operacion": operacion},
        )
        raise REAUTENTICACION_REQUERIDA


@router.post("/refrescar", response_model=TokenAcceso)
def refrescar(datos: Refresco, request: Request) -> TokenAcceso:
    """Rota el token: cada refresco entrega uno nuevo y quema el anterior (V10.4.5).

    Si llega uno ya usado, alguien lo copió: se revoca la sesión entera.
    La sesión no pasa de su vencimiento absoluto por mucho que se refresque (V10.4.8).
    """
    peticion = datos_de_peticion(request)
    resultado = "invalido"
    with transaccion() as db:
        fila = db.execute(
            select(TokenRefresco, SesionUsuario, Usuario)
            .join(SesionUsuario, SesionUsuario.id == TokenRefresco.sesion_id)
            .join(Usuario, Usuario.id == SesionUsuario.usuario_id)
            .where(TokenRefresco.token_hash == seguridad.hash_de_token(datos.token_refresco))
            .with_for_update(of=(TokenRefresco, SesionUsuario))
        ).first()
        if fila is not None:
            token, sesion, usuario = fila
            usuario_id = usuario.id
            if token.usado_en is not None:
                sesion.revocada_en = sesion.revocada_en or ahora()
                resultado = "reusado"
            elif not sesion_vigente(sesion, usuario):
                resultado = "sesion_no_vigente"
            else:
                token.usado_en = ahora()
                sesion.ultima_actividad = ahora()
                nuevo = nuevo_token_de_refresco(db, sesion.id)
                acceso = seguridad.token_de_acceso(usuario.id, sesion.id)
                resultado = "ok"
    if resultado == "reusado":
        registrar_evento("refresco_reusado", "negado", peticion, usuario_id=usuario_id)
    if resultado != "ok":
        raise NO_AUTENTICADO
    return TokenAcceso(
        token_acceso=acceso, token_refresco=nuevo, expira_en_segundos=configuracion().jwt_minutos_acceso * 60
    )


@con_clave.post("/reautenticar", status_code=status.HTTP_204_NO_CONTENT)
def reautenticar(datos: Reautenticacion, ident: Identidad = Depends(identidad)) -> None:
    """Clave y código de nuevo, antes de una operación sensible (V7.5.3)."""
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id, with_for_update=True)
        frenada = bloqueado(usuario)
        valido = False
        if not frenada:
            if seguridad.verificar_clave(usuario.clave_hash, datos.clave):
                valido = verificar_codigo_y_anotar(usuario, datos.codigo)
            else:
                anotar_fallo(usuario)
        if valido:
            anotar_exito(usuario)
            sesion = db.get(SesionUsuario, ident.sesion_id, with_for_update=True)
            sesion.reautenticada_en = ahora()
    if frenada:
        registrar_evento("reautenticacion", "negado", ident.peticion, usuario_id=ident.usuario_id)
        raise DEMASIADOS_INTENTOS
    if not valido:
        registrar_evento("reautenticacion", "fallido", ident.peticion, usuario_id=ident.usuario_id)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clave o código incorrectos")
    registrar_evento("reautenticacion", "exitoso", ident.peticion, usuario_id=ident.usuario_id)


@router.get("/sesiones", response_model=list[SesionPropia])
def mis_sesiones(ident: Identidad = Depends(identidad)) -> list[SesionPropia]:
    """El usuario ve sus sesiones activas (V7.5.2)."""
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id)
        sesiones = db.scalars(
            select(SesionUsuario)
            .where(SesionUsuario.usuario_id == ident.usuario_id, SesionUsuario.revocada_en.is_(None))
            .order_by(SesionUsuario.ultima_actividad.desc())
        ).all()
    return [
        SesionPropia(
            id=s.id,
            creada_en=s.creada_en,
            ultima_actividad=s.ultima_actividad,
            vence_en=s.vence_en,
            actual=s.id == ident.sesion_id,
        )
        for s in sesiones
        if sesion_vigente(s, usuario)
    ]


@router.post("/sesiones/{sesion_id}/cerrar", status_code=status.HTTP_204_NO_CONTENT)
def cerrar_una(sesion_id: UUID, ident: Identidad = Depends(identidad)) -> None:
    with transaccion(usuario=ident.usuario_id) as db:
        sesion = db.scalar(
            select(SesionUsuario)
            .where(SesionUsuario.id == sesion_id, SesionUsuario.usuario_id == ident.usuario_id)
            .with_for_update()
        )
        if sesion is None:
            raise NO_ENCONTRADO  # ajena o inexistente: lo mismo
        sesion.revocada_en = sesion.revocada_en or ahora()
    registrar_evento("sesion_cerrada", "exitoso", ident.peticion, usuario_id=ident.usuario_id)


@router.post("/sesiones/cerrar-otras", status_code=status.HTTP_204_NO_CONTENT)
def cerrar_otras(ident: Identidad = Depends(identidad)) -> None:
    with transaccion(usuario=ident.usuario_id) as db:
        n = cerrar_sesiones(db, ident.usuario_id, salvo=ident.sesion_id)
    registrar_evento("sesiones_cerradas", "exitoso", ident.peticion, usuario_id=ident.usuario_id, detalle={"n": n})


@con_clave.post("/clave", status_code=status.HTTP_204_NO_CONTENT)
def cambiar_clave(datos: CambioDeClave, ident: Identidad = Depends(identidad)) -> None:
    """Pide reautenticación reciente (V7.5.1) y cierra las demás sesiones por defecto (V7.4.3)."""
    _exigir_reautenticacion(ident, "cambiar_clave")
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id, with_for_update=True)
        usuario.clave_hash = seguridad.hashear_clave(datos.clave_nueva)
        if datos.cerrar_otras_sesiones:
            cerrar_sesiones(db, ident.usuario_id, salvo=ident.sesion_id)
    registrar_evento("clave_cambiada", "exitoso", ident.peticion, usuario_id=ident.usuario_id)


@con_clave.post("/mfa/cambiar", response_model=Inscripcion)
def iniciar_cambio_mfa(ident: Identidad = Depends(identidad)) -> Inscripcion:
    """Genera un secreto nuevo pendiente. El actual sigue valiendo hasta confirmar."""
    _exigir_reautenticacion(ident, "cambiar_mfa")
    secreto = seguridad.nuevo_secreto_mfa()
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id, with_for_update=True)
        usuario.mfa_secreto_pendiente = seguridad.cifrar_secreto(secreto)
        correo = usuario.correo
    registrar_evento("mfa_cambio_iniciado", "exitoso", ident.peticion, usuario_id=ident.usuario_id)
    return Inscripcion(secreto=secreto, uri=seguridad.uri_de_inscripcion(secreto, correo))


@con_clave.post("/mfa/confirmar-cambio", status_code=status.HTTP_204_NO_CONTENT)
def confirmar_cambio_mfa(datos: ConfirmarCambioMfa, ident: Identidad = Depends(identidad)) -> None:
    _exigir_reautenticacion(ident, "cambiar_mfa")
    with transaccion(usuario=ident.usuario_id) as db:
        usuario = db.get(Usuario, ident.usuario_id, with_for_update=True)
        if usuario.mfa_secreto_pendiente is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "No hay un cambio de MFA en curso")
        frenada = bloqueado(usuario)
        paso = None
        if not frenada:
            nuevo = seguridad.descifrar_secreto(usuario.mfa_secreto_pendiente)
            paso = seguridad.verificar_codigo_mfa(nuevo, datos.codigo, None)
            if paso is None:
                anotar_fallo(usuario)
            else:
                usuario.mfa_secreto_cifrado = usuario.mfa_secreto_pendiente
                usuario.mfa_secreto_pendiente = None
                usuario.mfa_ultimo_paso = paso
                anotar_exito(usuario)
                if datos.cerrar_otras_sesiones:
                    cerrar_sesiones(db, ident.usuario_id, salvo=ident.sesion_id)
    if frenada:
        raise DEMASIADOS_INTENTOS
    if paso is None:
        registrar_evento("mfa_cambio", "fallido", ident.peticion, usuario_id=ident.usuario_id)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Código incorrecto")
    registrar_evento("mfa_cambio", "exitoso", ident.peticion, usuario_id=ident.usuario_id)
