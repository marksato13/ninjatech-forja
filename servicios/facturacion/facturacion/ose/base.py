"""Contrato del adaptador OSE. Cada OSE real (cuando Mark elija uno) se implementa
detrás de esta interfaz; el resto del módulo no cambia.

Las operaciones siguen los servicios del manual SEE (p. 14-22): sendBill (envío
síncrono que devuelve el CDR) y getStatusCdr (consulta del CDR por RUC, tipo,
serie y número). El resumen diario (sendSummary + getStatus con ticket) queda
para la rebanada 2.
"""

from dataclasses import dataclass
from typing import Protocol


class ErrorConexionOSE(Exception):
    """No hubo respuesta (timeout, red, 5xx). Se reintenta dentro del plazo."""


@dataclass(frozen=True)
class ExcepcionOSE:
    """SOAP fault sin CDR. El código decide si es del OSE (0100-0999) o de formato."""

    codigo: int
    mensaje: str


@dataclass(frozen=True)
class RespuestaOSE:
    cdr_zip: bytes | None = None
    excepcion: ExcepcionOSE | None = None

    def __post_init__(self) -> None:
        if (self.cdr_zip is None) == (self.excepcion is None):
            raise ValueError("La respuesta trae CDR o excepción, no ambos ni ninguno")


class AdaptadorOSE(Protocol):
    def enviar_comprobante(self, nombre_zip: str, zip_bytes: bytes) -> RespuestaOSE: ...

    def consultar_cdr(self, ruc: str, tipo: str, serie: str, numero: int) -> RespuestaOSE | None:
        """Devuelve el CDR si el OSE ya lo tiene, o None si no conoce el comprobante."""
        ...
