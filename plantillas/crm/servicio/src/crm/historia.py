"""La línea de tiempo de un contacto."""

from datetime import datetime
from uuid import UUID

from nucleo.auth.guardia import Trabajo
from nucleo.modelos import Usuario
from pydantic import BaseModel
from sqlalchemy import select

from crm.modelos import Actividad, Envio

ULTIMAS = 100


class ActividadSalida(BaseModel):
    id: UUID
    tipo: str
    texto: str
    autor: str | None
    ocurrida_en: datetime
    asunto: str | None
    envio: str | None  # estado del correo, si lo es


def historia(t: Trabajo, *, contacto: UUID | None = None, oportunidad: UUID | None = None) -> list[ActividadSalida]:
    consulta = (
        select(Actividad, Usuario.nombre, Envio.asunto, Envio.estado)
        .outerjoin(Usuario, Usuario.id == Actividad.autor_id)
        .outerjoin(Envio, Envio.id == Actividad.envio_id)
        .where(Actividad.oportunidad_id == oportunidad if oportunidad else Actividad.contacto_id == contacto)
        .order_by(Actividad.ocurrida_en.desc(), Actividad.id)
        .limit(ULTIMAS)
    )
    return [
        ActividadSalida(
            id=a.id, tipo=a.tipo, texto=a.texto, autor=autor, ocurrida_en=a.ocurrida_en, asunto=asunto, envio=estado
        )
        for a, autor, asunto, estado in t.db.execute(consulta)
    ]
