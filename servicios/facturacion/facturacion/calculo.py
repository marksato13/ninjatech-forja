"""Cálculo de importes con Decimal y redondeo comercial (mitad hacia arriba).

Precisión según la guía XML factura UBL 2.1 (sección 2.1): montos n(12,2);
cantidades y precios unitarios n(12,10).
Tasa: Cartilla IGV de SUNAT (2025): 18 % = 16 % IGV + 2 % IPM.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .catalogos import AfectacionIGV
from .dominio import Comprobante, Linea

DOS = Decimal("0.01")
DIEZ = Decimal("0.0000000001")
TASA_IGV_POR_DEFECTO = Decimal("18")


def r2(valor: Decimal) -> Decimal:
    return valor.quantize(DOS, rounding=ROUND_HALF_UP)


def r10(valor: Decimal) -> Decimal:
    return valor.quantize(DIEZ, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class LineaCalculada:
    linea: Linea
    valor_venta: Decimal  # cantidad x valor unitario, sin impuestos
    igv: Decimal
    precio_unitario: Decimal  # con impuestos (PriceTypeCode 01)
    porcentaje: Decimal


@dataclass(frozen=True)
class Totales:
    lineas: tuple[LineaCalculada, ...]
    base_por_afectacion: dict[AfectacionIGV, Decimal]
    igv_por_afectacion: dict[AfectacionIGV, Decimal]
    valor_venta: Decimal  # LineExtensionAmount
    total_igv: Decimal  # TaxTotal/TaxAmount
    precio_venta: Decimal  # TaxInclusiveAmount
    importe_total: Decimal  # PayableAmount


def calcular(comprobante: Comprobante, tasa_igv: Decimal = TASA_IGV_POR_DEFECTO) -> Totales:
    if isinstance(tasa_igv, float):
        raise TypeError("tasa_igv debe ser Decimal")
    factor = tasa_igv / Decimal(100)
    calculadas: list[LineaCalculada] = []
    base: dict[AfectacionIGV, Decimal] = defaultdict(lambda: Decimal("0.00"))
    igv: dict[AfectacionIGV, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for linea in comprobante.lineas:
        valor_venta = r2(linea.cantidad * linea.valor_unitario)
        if linea.afectacion == AfectacionIGV.GRAVADO:
            igv_linea = r2(valor_venta * factor)
            precio = r10(linea.valor_unitario * (1 + factor))
            porcentaje = r2(tasa_igv)
        else:
            igv_linea = Decimal("0.00")
            precio = r10(linea.valor_unitario)
            porcentaje = Decimal("0.00")
        calculadas.append(LineaCalculada(linea, valor_venta, igv_linea, precio, porcentaje))
        base[linea.afectacion] += valor_venta
        igv[linea.afectacion] += igv_linea
    valor = sum((c.valor_venta for c in calculadas), Decimal("0.00"))
    total_igv = sum((c.igv for c in calculadas), Decimal("0.00"))
    precio_venta = valor + total_igv
    return Totales(
        lineas=tuple(calculadas),
        base_por_afectacion=dict(base),
        igv_por_afectacion=dict(igv),
        valor_venta=r2(valor),
        total_igv=r2(total_igv),
        precio_venta=r2(precio_venta),
        importe_total=r2(precio_venta),
    )
