"""Consultas que repiten las plantillas."""

from uuid import UUID

from sqlalchemy import ColumnElement, func, select

from nucleo.auth.guardia import Trabajo
from nucleo.modelos import Membresia, Usuario


def activas(t: Trabajo):
    """Membresías vigentes de la empresa: con ellas se decide a quién le llega algo."""
    return select(Membresia.usuario_id).where(
        Membresia.organization_id == t.contexto.organizacion_id, Membresia.estado == "activa"
    )


def nombres(t: Trabajo, ids: set[UUID | None]) -> dict[UUID, str]:
    filas = t.db.execute(select(Usuario.id, Usuario.nombre).where(Usuario.id.in_({i for i in ids if i})))
    return {i: nombre for i, nombre in filas}


_CON, _SIN = "áéíóúüàèìòùâêîôûñ", "aeiouuaeiouaeioun"


def contiene(columna, palabras: list[str]) -> ColumnElement[bool]:
    """Están todas las palabras, sin distinguir tildes ni mayúsculas."""
    llano = func.translate(func.lower(func.coalesce(columna, "")), _CON, _SIN)
    tabla = str.maketrans(_CON, _SIN)
    condicion = None
    for palabra in palabras:
        una = llano.contains(palabra.lower().translate(tabla), autoescape=True)
        condicion = una if condicion is None else condicion & una
    return condicion
