import io
import zipfile

import pytest

from facturacion.cdr import CDRInvalido, EstadoComprobante, clasificar_codigo, leer_cdr


@pytest.mark.parametrize(
    ("codigo", "estado"),
    [
        (0, EstadoComprobante.ACEPTADO),
        (100, EstadoComprobante.PENDIENTE_REENVIO),
        (999, EstadoComprobante.PENDIENTE_REENVIO),
        (1000, EstadoComprobante.ERROR_FORMATO),
        (1999, EstadoComprobante.ERROR_FORMATO),
        (2000, EstadoComprobante.RECHAZADO),
        (3999, EstadoComprobante.RECHAZADO),
        (4000, EstadoComprobante.ACEPTADO_CON_OBSERVACIONES),
    ],
)
def test_rangos_del_manual(codigo, estado):
    assert clasificar_codigo(codigo) == estado


def test_codigo_fuera_de_rango():
    with pytest.raises(CDRInvalido):
        clasificar_codigo(50)


def _zip(nombre, contenido):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as zf:
        zf.writestr(nombre, contenido)
    return b.getvalue()


CDR = b"""<?xml version="1.0" encoding="UTF-8"?>
<ar:ApplicationResponse xmlns:ar="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"
 xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
 <cbc:Note>4000 - Observacion de prueba</cbc:Note>
 <cac:DocumentResponse><cac:Response><cbc:ResponseCode>0</cbc:ResponseCode>
 <cbc:Description>La Factura numero F001-1, ha sido aceptada</cbc:Description></cac:Response>
 <cac:DocumentReference><cbc:ID>F001-1</cbc:ID></cac:DocumentReference></cac:DocumentResponse>
</ar:ApplicationResponse>"""


def test_cero_con_notas_es_aceptado_con_observaciones():
    lectura = leer_cdr(_zip("R-20000000001-01-F001-1.xml", CDR), "20000000001-01-F001-1")
    assert lectura.estado == EstadoComprobante.ACEPTADO_CON_OBSERVACIONES
    assert lectura.observaciones[0].codigo == "4000"
    assert lectura.documento == "F001-1"
    assert lectura.firma_valida is False  # este CDR de prueba no está firmado


def test_zip_sin_el_archivo_esperado():
    with pytest.raises(CDRInvalido):
        leer_cdr(_zip("R-otro.xml", CDR), "20000000001-01-F001-1")
    with pytest.raises(CDRInvalido):
        leer_cdr(b"no es zip", "x")


def test_cdr_con_entidad_externa_no_se_resuelve(tmp_path):
    secreto = tmp_path / "secreto.txt"
    secreto.write_text("NO-DEBE-SALIR")
    hostil = f"""<?xml version="1.0"?>
<!DOCTYPE r [<!ENTITY x SYSTEM "file://{secreto}">]>
<ApplicationResponse xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
<cac:DocumentResponse><cac:Response><cbc:ResponseCode>0</cbc:ResponseCode>
<cbc:Description>&x;</cbc:Description></cac:Response></cac:DocumentResponse></ApplicationResponse>""".encode()
    lectura = leer_cdr(_zip("R-a.xml", hostil), "a")
    assert "NO-DEBE-SALIR" not in lectura.descripcion
