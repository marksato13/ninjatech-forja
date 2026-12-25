"""Auditoría de negocio: toda mutación deja quién, qué, antes y después.

Se escribe en la misma transacción que la mutación: si una falla, fallan las dos.
"""

from typing import Any
from uuid import UUID

from nucleo.auth.guardia import Trabajo
from nucleo.modelos import RegistroAuditoria


def registrar(
    trabajo: Trabajo,
    *,
    accion: str,
    entidad: str,
    entidad_id: UUID,
    antes: dict[str, Any] | None = None,
    despues: dict[str, Any] | None = None,
) -> None:
    ctx = trabajo.contexto
    trabajo.db.add(
        RegistroAuditoria(
            organization_id=ctx.organizacion_id,
            actor_id=ctx.usuario_id,
            modo_soporte=False,
            accion=accion,
            entidad=entidad,
            entidad_id=entidad_id,
            antes=antes,
            despues=despues,
            peticion_id=ctx.peticion.peticion_id,
            ip=ctx.peticion.ip,
        )
    )
    trabajo.db.flush()
