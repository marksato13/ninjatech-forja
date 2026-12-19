"""Catálogos SUNAT usados por el módulo.

Fuente: Anexo N.° 8 - Catálogo de códigos (RS 318-2017, Anexo V),
https://www.sunat.gob.pe/legislacion/superin/2017/anexosV-318-2017.pdf
"""

from enum import StrEnum


class TipoComprobante(StrEnum):
    """Catálogo 01."""

    FACTURA = "01"
    BOLETA = "03"
    NOTA_CREDITO = "07"
    NOTA_DEBITO = "08"


class TipoDocumentoIdentidad(StrEnum):
    """Catálogo 06."""

    NO_DOMICILIADO_SIN_RUC = "0"
    DNI = "1"
    CARNET_EXTRANJERIA = "4"
    RUC = "6"
    PASAPORTE = "7"
    CEDULA_DIPLOMATICA = "A"


class AfectacionIGV(StrEnum):
    """Catálogo 07 (solo operaciones onerosas en esta rebanada)."""

    GRAVADO = "10"
    EXONERADO = "20"
    INAFECTO = "30"


# Catálogo 05: tributo por afectación -> (código, nombre, código internacional, categoría)
TRIBUTO_POR_AFECTACION: dict[AfectacionIGV, tuple[str, str, str, str]] = {
    AfectacionIGV.GRAVADO: ("1000", "IGV", "VAT", "S"),
    AfectacionIGV.EXONERADO: ("9997", "EXO", "VAT", "E"),
    AfectacionIGV.INAFECTO: ("9998", "INA", "FRE", "O"),
}

# Catálogo 51: tipo de operación.
TIPO_OPERACION_VENTA_INTERNA = "0101"

# Catálogo 52: leyenda "monto en letras" (opcional según la guía de factura, sección 10).
LEYENDA_MONTO_EN_LETRAS = "1000"

# Moneda: ISO 4217 (guía XML factura UBL 2.1, p. 34).
MONEDA_SOLES = "PEN"
