import pytest
from conftest import generar_certificado, hacer_boleta, hacer_factura
from lxml import etree

from facturacion.calculo import calcular
from facturacion.empaquetado import empaquetar, nombre_base
from facturacion.firma import CertificadoFirma, ErrorFirma, FirmanteXMLDSig, verificar_firma
from facturacion.ubl import NS, generar_xml


def _x(raiz, ruta):
    return raiz.xpath(ruta, namespaces={k or "inv": v for k, v in NS.items()})


def test_estructura_factura(emisor, reloj):
    c = hacer_factura(emisor, reloj)
    raiz = etree.fromstring(generar_xml(c, calcular(c)))
    assert etree.QName(raiz).localname == "Invoice"
    assert _x(raiz, "cbc:UBLVersionID/text()") == ["2.1"]
    assert _x(raiz, "cbc:CustomizationID/text()") == ["2.0"]
    assert _x(raiz, "cbc:ProfileID/text()") == ["0101"]
    assert _x(raiz, "cbc:ID/text()") == ["F001-1"]
    # 15:00 UTC = 10:00 en Lima
    assert _x(raiz, "cbc:IssueDate/text()") == ["2026-12-19"]
    assert _x(raiz, "cbc:IssueTime/text()") == ["10:00:00"]
    assert _x(raiz, "cbc:InvoiceTypeCode/text()") == ["01"]
    assert _x(raiz, "cac:AccountingSupplierParty//cbc:CompanyID/@schemeID") == ["6"]
    assert _x(raiz, "cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory/cac:TaxScheme/cbc:ID/text()") == ["1000"]
    assert _x(raiz, "cac:LegalMonetaryTotal/cbc:PayableAmount/text()") == ["237.19"]
    assert _x(raiz, "cac:InvoiceLine[2]/cac:Price/cbc:PriceAmount/text()") == ["50.505"]
    assert _x(raiz, "cac:InvoiceLine[1]//cbc:TaxExemptionReasonCode/text()") == ["10"]
    # El primer hijo es el hueco de la firma (guía p. 25).
    assert etree.QName(raiz[0]).localname == "UBLExtensions"


def test_boleta_usa_tipo_03(emisor, reloj):
    c = hacer_boleta(emisor, reloj)
    raiz = etree.fromstring(generar_xml(c, calcular(c)))
    assert _x(raiz, "cbc:InvoiceTypeCode/text()") == ["03"]
    assert _x(raiz, "cac:AccountingCustomerParty//cbc:CompanyID/@schemeID") == ["1"]


def test_nombre_y_zip(emisor, reloj):
    c = hacer_factura(emisor, reloj, correlativo="00000012")
    assert nombre_base(c) == "20000000001-01-F001-12"  # manual SEE p. 7
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(empaquetar(nombre_base(c), b"<a/>"))) as zf:
        assert zf.namelist() == ["20000000001-01-F001-12.xml"]


@pytest.mark.parametrize("algoritmo", ["sha256", "sha1"])
def test_firma_valida_y_detecta_cambios(emisor, reloj, pem_emisor, algoritmo):
    firmante = FirmanteXMLDSig(CertificadoFirma.desde_pem(*pem_emisor), algoritmo=algoritmo)
    c = hacer_factura(emisor, reloj)
    firmado = firmante.firmar(generar_xml(c, calcular(c)))
    assert verificar_firma(firmado)
    raiz = etree.fromstring(firmado)
    firma = _x(raiz, "ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent/ds:Signature")
    assert len(firma) == 1 and firma[0].get("Id") == "SignatureNT"
    assert _x(firma[0], "ds:SignedInfo/ds:Reference/@URI") == [""]
    # Tocar un monto después de firmar rompe la firma (manual SEE p. 28).
    alterado = firmado.replace(b">237.19<", b">1.00<")
    assert alterado != firmado
    assert not verificar_firma(alterado)


def test_firma_verificable_por_libreria_independiente(emisor, reloj, pem_emisor, firmante):
    signxml = pytest.importorskip("signxml")
    from signxml import XMLVerifier

    c = hacer_factura(emisor, reloj)
    firmado = firmante.firmar(generar_xml(c, calcular(c)))
    XMLVerifier().verify(firmado, x509_cert=pem_emisor[0].decode())
    assert signxml


def test_certificado_debil_o_que_no_corresponde(pem_emisor):
    cert_otro, clave_otra = generar_certificado("OTRO", "X")
    with pytest.raises(ErrorFirma):
        CertificadoFirma.desde_pem(pem_emisor[0], clave_otra)
    assert cert_otro


def test_no_firma_dos_veces(emisor, reloj, firmante):
    c = hacer_factura(emisor, reloj)
    firmado = firmante.firmar(generar_xml(c, calcular(c)))
    with pytest.raises(ErrorFirma):
        firmante.firmar(firmado)
