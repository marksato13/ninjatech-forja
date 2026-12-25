"""Configuración leída de variables de entorno. Ver .env.example."""

import os
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .firma import CertificadoFirma, FirmanteXMLDSig


@dataclass(frozen=True)
class ConfigFacturacion:
    tasa_igv: Decimal = Decimal("18")  # Cartilla IGV SUNAT: 16 % IGV + 2 % IPM
    plazo_envio_dias: int = 3  # RS 117-2017 art. 15.1
    # El manual SEE (p. 14-15) manda las boletas por resumen diario. Si el OSE elegido
    # acepta boletas una por una, se cambia a "individual".
    envio_boletas: str = "resumen"
    reintento_base_minutos: int = 2
    reintento_max_minutos: int = 60

    @classmethod
    def desde_entorno(cls) -> "ConfigFacturacion":
        return cls(
            tasa_igv=Decimal(os.environ.get("FACTURACION_TASA_IGV", "18")),
            plazo_envio_dias=int(os.environ.get("FACTURACION_PLAZO_ENVIO_DIAS", "3")),
            envio_boletas=os.environ.get("FACTURACION_ENVIO_BOLETAS", "resumen"),
        )


def firmante_desde_entorno() -> FirmanteXMLDSig:
    """Lee el certificado de las rutas del entorno. Nunca se versiona un certificado real."""
    cert = Path(os.environ["FACTURACION_CERT_PEM_PATH"]).read_bytes()
    clave = Path(os.environ["FACTURACION_KEY_PEM_PATH"]).read_bytes()
    password = os.environ.get("FACTURACION_KEY_PASSWORD") or None
    return FirmanteXMLDSig(
        CertificadoFirma.desde_pem(cert, clave, password.encode() if password else None),
        algoritmo=os.environ.get("FACTURACION_ALGORITMO_FIRMA", "sha256"),
    )
