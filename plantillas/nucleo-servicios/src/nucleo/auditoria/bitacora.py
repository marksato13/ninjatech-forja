"""Bitácora de seguridad (T-13, sección 9).

Va en su propia transacción: una autorización negada queda registrada aunque la
petición se revierta. La aplicación solo puede insertar en esta tabla.

Pendiente (rebanada 5): reenviarla a un sistema separado (Wazuh, según T-63),
para que una intrusión en la aplicación no pueda borrar su rastro (V16.4.3).
"""

import json
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from nucleo.comun.peticion import DatosPeticion
from nucleo.db import motor

_log = logging.getLogger("nucleo.bitacora")

# Nunca se registran estas claves, aunque alguien las pase en el detalle (V16.2.5).
_PROHIBIDAS = {"clave", "password", "token", "codigo", "secreto"}


def registrar_evento(
    evento: str,
    resultado: str,
    peticion: DatosPeticion | None,
    *,
    usuario_id: UUID | None = None,
    organizacion_id: UUID | None = None,
    modo_soporte: bool = False,
    detalle: dict | None = None,
) -> None:
    limpio = {k: v for k, v in (detalle or {}).items() if k.lower() not in _PROHIBIDAS}
    try:
        with motor().begin() as conexion:
            conexion.execute(
                text(
                    "INSERT INTO bitacora_seguridad"
                    " (evento, resultado, usuario_id, organization_id, modo_soporte, detalle, peticion_id, ip)"
                    " VALUES (:evento, :resultado, :usuario, :org, :soporte, CAST(:detalle AS jsonb), :pid, :ip)"
                ),
                {
                    "evento": evento,
                    "resultado": resultado,
                    "usuario": usuario_id,
                    "org": organizacion_id,
                    "soporte": modo_soporte,
                    "detalle": json.dumps(limpio, default=str),
                    "pid": peticion.peticion_id if peticion else None,
                    "ip": peticion.ip if peticion else None,
                },
            )
    except SQLAlchemyError:  # la bitácora no debe tumbar la respuesta, pero el fallo se ve
        _log.exception("No se pudo escribir en la bitácora de seguridad: %s", evento)
