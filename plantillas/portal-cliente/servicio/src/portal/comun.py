"""Piezas que comparten las rutas del portal."""

from uuid import UUID

from fastapi import HTTPException, status
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina, hoy
from nucleo.modelos import Cliente
from sqlalchemy import select

__all__ = ["FILAS_POR_PAGINA", "Entrada", "Pagina", "cliente_destino", "hoy"]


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
