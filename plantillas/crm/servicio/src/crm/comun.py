"""Lo que comparten los módulos."""

from dataclasses import dataclass
from uuid import UUID

from nucleo.auth.guardia import Trabajo
from sqlalchemy.orm import Session

from crm.modelos import Actividad


@dataclass(frozen=True)
class Obra:
    """Quién hace algo y dónde. `actor` es nulo si lo hace una entrada de interesados."""

    db: Session
    org: UUID
    actor: UUID | None


def obra_de(t: Trabajo) -> Obra:
    return Obra(t.db, t.contexto.organizacion_id, t.contexto.usuario_id)


def anotar(
    o: Obra,
    tipo: str,
    texto: str,
    *,
    contacto: UUID,
    oportunidad: UUID | None = None,
    envio: UUID | None = None,
) -> None:
    """Añade un hecho a la historia del contacto."""
    o.db.add(
        Actividad(
            organization_id=o.org,
            contacto_id=contacto,
            oportunidad_id=oportunidad,
            envio_id=envio,
            tipo=tipo,
            texto=texto,
            autor_id=o.actor,
        )
    )
    o.db.flush()
