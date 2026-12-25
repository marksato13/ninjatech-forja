"""Consultas que comparten los módulos."""

from nucleo.auth.guardia import Trabajo
from sqlalchemy import select

from intranet.modelos import Ficha


def es_admin(t: Trabajo) -> bool:
    return t.contexto.rol == "admin"


def area_propia(t: Trabajo) -> str | None:
    return t.db.scalar(select(Ficha.area).where(Ficha.usuario_id == t.contexto.usuario_id))
