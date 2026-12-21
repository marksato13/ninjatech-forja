"""Reglas de sesión compartidas por las rutas de autenticación."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from nucleo.auth import seguridad
from nucleo.config import configuracion
from nucleo.modelos import SesionUsuario, TokenRefresco, Usuario


def ahora() -> datetime:
    return datetime.now(UTC)


# ---- Freno de intentos ---------------------------------------------------
# Por cuenta, y cuenta juntos los fallos de clave y de código MFA: sin esto,
# 6 dígitos se adivinan por fuerza bruta. El freno por IP necesita Redis
# (rebanada 4) y queda pendiente.


def bloqueado(usuario: Usuario) -> bool:
    return usuario.bloqueado_hasta is not None and usuario.bloqueado_hasta > ahora()


def anotar_fallo(usuario: Usuario) -> None:
    cfg = configuracion()
    usuario.intentos_fallidos = (usuario.intentos_fallidos or 0) + 1
    if usuario.intentos_fallidos >= cfg.intentos_maximos:
        usuario.bloqueado_hasta = ahora() + timedelta(minutes=cfg.minutos_de_bloqueo)
        usuario.intentos_fallidos = 0


def anotar_exito(usuario: Usuario) -> None:
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None


def verificar_codigo_y_anotar(usuario: Usuario, codigo: str) -> bool:
    """Comprueba el TOTP vigente del usuario, marca el paso usado y anota el resultado."""
    if usuario.mfa_secreto_cifrado is None:
        return False
    secreto = seguridad.descifrar_secreto(usuario.mfa_secreto_cifrado)
    paso = seguridad.verificar_codigo_mfa(secreto, codigo, usuario.mfa_ultimo_paso)
    if paso is None:
        anotar_fallo(usuario)
        return False
    usuario.mfa_ultimo_paso = paso
    return True


# ---- Sesiones y tokens ---------------------------------------------------


def nuevo_token_de_refresco(db: Session, sesion_id: UUID) -> str:
    """Token opaco de 256 bits. En la base solo queda su hash."""
    token = secrets.token_urlsafe(32)
    db.add(TokenRefresco(sesion_id=sesion_id, token_hash=seguridad.hash_de_token(token)))
    return token


def abrir_sesion(db: Session, usuario_id: UUID) -> tuple[UUID, str, str]:
    sesion = SesionUsuario(
        usuario_id=usuario_id, vence_en=ahora() + timedelta(hours=configuracion().sesion_horas_maximas)
    )
    db.add(sesion)
    db.flush()
    refresco = nuevo_token_de_refresco(db, sesion.id)
    db.flush()
    return sesion.id, seguridad.token_de_acceso(usuario_id, sesion.id), refresco


def sesion_vigente(sesion: SesionUsuario, usuario: Usuario) -> bool:
    inactividad = timedelta(minutes=configuracion().sesion_minutos_inactividad)
    momento = ahora()
    return (
        sesion.revocada_en is None
        and sesion.vence_en > momento
        and sesion.ultima_actividad + inactividad > momento
        and usuario.estado == "activo"
    )


def cerrar_sesiones(db: Session, usuario_id: UUID, *, salvo: UUID | None = None) -> int:
    consulta = update(SesionUsuario).where(SesionUsuario.usuario_id == usuario_id, SesionUsuario.revocada_en.is_(None))
    if salvo is not None:
        consulta = consulta.where(SesionUsuario.id != salvo)
    return db.execute(consulta.values(revocada_en=ahora())).rowcount
