"""Piezas que comparten las rutas del portal."""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Query, status
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo
from nucleo.modelos import Cliente
from pydantic import BaseModel
from sqlalchemy import select

FILAS_POR_PAGINA = 50
_LIMA = ZoneInfo("America/Lima")

Pagina = Query(default=1, ge=1, le=10_000)


class Entrada(BaseModel):
    """Cuerpo de una petición: sin campos de más y sin espacios sobrantes (V15.3.3)."""

    model_config = {"extra": "forbid", "str_strip_whitespace": True}


def hoy() -> date:
    """El día en Perú. En UTC, un cobro vencería cinco horas antes."""
    return datetime.now(_LIMA).date()


def cliente_destino(t: Trabajo, pedido: UUID | None) -> UUID:
    """Para quién es lo que se crea. A una persona cliente no se le pregunta: es el suyo."""
    propio = t.contexto.cliente_id
    if propio is not None:
        if pedido not in (None, propio):
            raise NO_ENCONTRADO
        return propio
    if pedido is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Elija el cliente")
    if t.db.scalar(select(Cliente.id).where(Cliente.id == pedido)) is None:
        raise NO_ENCONTRADO
    return pedido
