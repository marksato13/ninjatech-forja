from datetime import datetime
from decimal import Decimal

import pytest
from conftest import ORG, hacer_factura

from facturacion.calculo import calcular
from facturacion.catalogos import AfectacionIGV, TipoComprobante, TipoDocumentoIdentidad
from facturacion.dominio import Adquirente, Comprobante, ComprobanteInvalido, Emisor, Linea
from facturacion.letras import entero_a_letras, monto_en_letras


def test_totales_con_decimal_y_redondeo(emisor, reloj):
    t = calcular(hacer_factura(emisor, reloj))
    # 100.00 + 2 x 50.505 = 201.01 ; IGV 18 %: 18.00 + 18.18 = 36.18
    assert t.valor_venta == Decimal("201.01")
    assert t.total_igv == Decimal("36.18")
    assert t.importe_total == Decimal("237.19")
    assert all(isinstance(x.valor_venta, Decimal) for x in t.lineas)


def test_linea_exonerada_no_lleva_igv(emisor, reloj):
    lineas = (
        Linea("Gravado", Decimal("1"), Decimal("100")),
        Linea("Exonerado", Decimal("1"), Decimal("50"), afectacion=AfectacionIGV.EXONERADO),
    )
    t = calcular(hacer_factura(emisor, reloj, lineas=lineas))
    assert t.igv_por_afectacion[AfectacionIGV.EXONERADO] == Decimal("0.00")
    assert t.base_por_afectacion[AfectacionIGV.EXONERADO] == Decimal("50.00")
    assert t.importe_total == Decimal("168.00")


def test_rechaza_float():
    with pytest.raises(ComprobanteInvalido):
        Linea("x", 1.0, Decimal("1"))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("serie", "tipo"),
    [("B001", TipoComprobante.FACTURA), ("F01", TipoComprobante.FACTURA), ("F001", TipoComprobante.BOLETA)],
)
def test_serie_segun_tipo(emisor, reloj, serie, tipo):
    with pytest.raises(ComprobanteInvalido):
        Comprobante(
            ORG,
            tipo,
            serie,
            "1",
            reloj(),
            emisor,
            Adquirente(TipoDocumentoIdentidad.RUC, "20000000002", "X"),
            (Linea("a", Decimal("1"), Decimal("1")),),
        )


def test_correlativo_y_fecha(emisor, reloj):
    with pytest.raises(ComprobanteInvalido):
        hacer_factura(emisor, reloj, correlativo="123456789")
    with pytest.raises(ComprobanteInvalido):
        Comprobante(
            ORG,
            TipoComprobante.FACTURA,
            "F001",
            "1",
            datetime(2026, 12, 19),
            emisor,
            Adquirente(TipoDocumentoIdentidad.RUC, "20000000002", "X"),
            (Linea("a", Decimal("1"), Decimal("1")),),
        )


def test_factura_exige_ruc_del_cliente(emisor, reloj):
    with pytest.raises(ComprobanteInvalido):
        Comprobante(
            ORG,
            TipoComprobante.FACTURA,
            "F001",
            "1",
            reloj(),
            emisor,
            Adquirente(TipoDocumentoIdentidad.DNI, "00000001", "X"),
            (Linea("a", Decimal("1"), Decimal("1")),),
        )


def test_ruc_emisor():
    with pytest.raises(ComprobanteInvalido):
        Emisor("2000000000", "X")


@pytest.mark.parametrize(
    ("n", "texto"),
    [
        (0, "CERO"),
        (1, "UNO"),
        (15, "QUINCE"),
        (21, "VEINTIUNO"),
        (100, "CIEN"),
        (101, "CIENTO UNO"),
        (1000, "MIL"),
        (1858, "MIL OCHOCIENTOS CINCUENTA Y OCHO"),
        (21000, "VEINTIUN MIL"),
        (1000000, "UN MILLON"),
        (2500300, "DOS MILLONES QUINIENTOS MIL TRESCIENTOS"),
    ],
)
def test_letras(n, texto):
    assert entero_a_letras(n) == texto


def test_monto_en_letras_como_la_guia():
    assert monto_en_letras(Decimal("1858.59")) == "MIL OCHOCIENTOS CINCUENTA Y OCHO CON 59/100 SOLES"
