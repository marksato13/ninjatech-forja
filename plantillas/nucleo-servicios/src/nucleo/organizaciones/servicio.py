"""Alta de usuarios por invitación. Nadie elige la clave de otro."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from nucleo.auth import seguridad
from nucleo.config import configuracion
from nucleo.modelos import Usuario


def usuario_por_invitacion(db: Session, correo: str, nombre: str) -> tuple[Usuario, str | None]:
    """Devuelve el usuario existente, o uno nuevo pendiente con su token de activación.

    El token se devuelve una sola vez y en la base solo queda su hash. Enviarlo
    por correo es de la rebanada de adaptadores; mientras, lo entrega quien invita.
    """
    existente = db.scalar(select(Usuario).where(func.lower(Usuario.correo) == correo.lower()))
    if existente is not None:
        return existente, None
    token, token_hash = seguridad.nuevo_token_de_activacion()
    nuevo = Usuario(
        correo=correo,
        nombre=nombre,
        estado="pendiente",
        activacion_hash=token_hash,
        activacion_vence_en=datetime.now(UTC) + timedelta(hours=configuracion().horas_vigencia_invitacion),
    )
    db.add(nuevo)
    db.flush()
    return nuevo, token
