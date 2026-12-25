"""Piezas que repiten las rutas de las plantillas."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import Query
from pydantic import BaseModel

FILAS_POR_PAGINA = 50
_LIMA = ZoneInfo("America/Lima")

Pagina = Query(default=1, ge=1, le=10_000)


class Entrada(BaseModel):
    """Cuerpo de una petición: sin campos de más y sin espacios sobrantes (V15.3.3)."""

    model_config = {"extra": "forbid", "str_strip_whitespace": True}


def hoy() -> date:
    """El día en Perú. En UTC, un vencimiento llegaría cinco horas antes."""
    return datetime.now(_LIMA).date()
