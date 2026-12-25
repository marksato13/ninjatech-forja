"""Interfaz mínima con el núcleo de T-14 (PR #1, plantillas/nucleo-servicios).

El módulo solo necesita dos cosas del núcleo: qué empresa hace la petición y una
sesión de base de datos con esa empresa ya fijada (RLS). En T-14 eso es `Trabajo`
(guardia.py): `trabajo.contexto.organizacion_id` y su transacción.

Mientras no se enlace, la dependencia responde 501: ninguna ruta de facturación
queda abierta sin la guardia del núcleo. Para enlazar, la app del núcleo hace:

    app.dependency_overrides[contexto_facturacion] = adaptador_desde_trabajo

donde el adaptador devuelve ContextoFacturacion(trabajo.contexto.organizacion_id,
trabajo.sesion, emisor_de_la_organizacion). Además se requiere un permiso
"facturacion:emitir" en el catálogo de roles del núcleo (pendiente, ver README).
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from .dominio import Emisor


class ProveedorEmisor(Protocol):
    def emisor_de(self, organization_id: UUID) -> Emisor:
        """Datos del emisor (RUC, razón social) configurados para la empresa.

        Nunca se toman del cuerpo de la petición: así nadie emite a nombre de otro RUC.
        """
        ...


@dataclass(frozen=True)
class ContextoFacturacion:
    organization_id: UUID
    sesion: Session
    emisor: Emisor


def contexto_facturacion() -> ContextoFacturacion:
    raise HTTPException(
        status.HTTP_501_NOT_IMPLEMENTED,
        "Facturación sin enlazar a la guardia del núcleo (T-14)",
    )
