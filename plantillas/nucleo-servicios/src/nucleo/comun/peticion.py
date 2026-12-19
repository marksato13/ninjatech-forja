"""Identificador de petición e IP de origen, para auditoría y bitácora."""

import re
import uuid
from dataclasses import dataclass

from fastapi import Request

_ID_VALIDO = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


@dataclass(frozen=True)
class DatosPeticion:
    peticion_id: str
    ip: str | None


async def middleware_de_peticion(request: Request, call_next):
    entrante = request.headers.get("x-request-id", "")
    peticion_id = entrante if _ID_VALIDO.fullmatch(entrante) else uuid.uuid4().hex
    request.state.peticion_id = peticion_id
    respuesta = await call_next(request)
    respuesta.headers["X-Request-ID"] = peticion_id
    return respuesta


def datos_de_peticion(request: Request) -> DatosPeticion:
    # La IP real detrás de un proxy la resuelve el servidor (uvicorn
    # --forwarded-allow-ips con la IP del proxy de confianza), no esta función.
    return DatosPeticion(
        peticion_id=getattr(request.state, "peticion_id", uuid.uuid4().hex),
        ip=request.client.host if request.client else None,
    )
