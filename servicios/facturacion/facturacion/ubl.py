"""Generación del XML UBL 2.1 (Invoice) para factura y boleta.

Estructura y orden según la Guía de elaboración XML Factura Electrónica UBL 2.1
(SUNAT, mayo 2017) y la guía de Boleta UBL 2.1:
https://cpe.sunat.gob.pe/sites/default/files/inline-files/guia+xml+factura+version%202-1+1+0%20(2)_0%20(2).pdf
Los namespaces son los del estándar OASIS UBL 2.1.
"""

from zoneinfo import ZoneInfo

from lxml import etree

from .calculo import Totales
from .catalogos import TIPO_OPERACION_VENTA_INTERNA, TRIBUTO_POR_AFECTACION
from .dominio import Comprobante

NS = {
    None: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "ext": "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}
LIMA = ZoneInfo("America/Lima")
ID_FIRMA = "SignatureNT"

# Parser endurecido para XML que llega de fuera (CDR del OSE): sin entidades externas,
# sin red y sin árboles gigantes.
PARSER_SEGURO = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False, load_dtd=False)


def parsear(xml: bytes):
    return etree.fromstring(xml, parser=PARSER_SEGURO)


def _q(prefijo: str, nombre: str) -> str:
    return f"{{{NS[prefijo]}}}{nombre}"


def _sub(padre, prefijo: str, nombre: str, texto: str | None = None, **attrs):
    el = etree.SubElement(padre, _q(prefijo, nombre), {k: v for k, v in attrs.items()})
    if texto is not None:
        el.text = texto
    return el


def _monto(padre, nombre: str, valor, moneda: str):
    return _sub(padre, "cbc", nombre, f"{valor:.2f}", currencyID=moneda)


def generar_xml(comprobante: Comprobante, totales: Totales) -> bytes:
    """Devuelve el XML sin firmar, con el hueco ext:ExtensionContent para la firma."""
    c, m = comprobante, comprobante.moneda
    raiz = etree.Element(_q(None, "Invoice"), nsmap=NS)

    # Guía p. 25: la firma XMLDSig va en el componente Extensions.
    ext = _sub(_sub(raiz, "ext", "UBLExtensions"), "ext", "UBLExtension")
    _sub(ext, "ext", "ExtensionContent")

    _sub(raiz, "cbc", "UBLVersionID", "2.1")  # p. 27
    _sub(raiz, "cbc", "CustomizationID", "2.0")  # p. 27
    _sub(
        raiz,
        "cbc",
        "ProfileID",
        TIPO_OPERACION_VENTA_INTERNA,  # p. 28, catálogo 51
        schemeName="Tipo de Operacion",
        schemeAgencyName="PE:SUNAT",
        schemeURI="urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo51",
    )
    _sub(raiz, "cbc", "ID", c.numero)  # p. 29: serie-correlativo
    local = c.emitido_en.astimezone(LIMA)
    _sub(raiz, "cbc", "IssueDate", local.strftime("%Y-%m-%d"))  # p. 30
    _sub(raiz, "cbc", "IssueTime", local.strftime("%H:%M:%S"))  # p. 31
    _sub(
        raiz,
        "cbc",
        "InvoiceTypeCode",
        c.tipo.value,  # p. 32, catálogo 01
        listAgencyName="PE:SUNAT",
        listName="Tipo de Documento",
        listURI="urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo01",
    )
    for codigo, texto in c.leyendas.items():  # p. 32-34, catálogo 52
        _sub(raiz, "cbc", "Note", texto, languageLocaleID=codigo)
    _sub(
        raiz,
        "cbc",
        "DocumentCurrencyCode",
        m,
        listID="ISO 4217 Alpha",
        listName="Currency",
        listAgencyName="United Nations Economic Commission for Europe",
    )

    # Referencia a la firma (guía p. 25-26).
    firma = _sub(raiz, "cac", "Signature")
    _sub(firma, "cbc", "ID", ID_FIRMA)
    parte = _sub(firma, "cac", "SignatoryParty")
    _sub(_sub(parte, "cac", "PartyIdentification"), "cbc", "ID", c.emisor.ruc)
    _sub(_sub(parte, "cac", "PartyName"), "cbc", "Name", c.emisor.razon_social)
    adj = _sub(firma, "cac", "DigitalSignatureAttachment")
    _sub(_sub(adj, "cac", "ExternalReference"), "cbc", "URI", f"#{ID_FIRMA}")

    # Emisor (guía p. 38-40).
    emisor = _sub(_sub(raiz, "cac", "AccountingSupplierParty"), "cac", "Party")
    if c.emisor.nombre_comercial:
        _sub(_sub(emisor, "cac", "PartyName"), "cbc", "Name", c.emisor.nombre_comercial)
    pts = _sub(emisor, "cac", "PartyTaxScheme")
    _sub(pts, "cbc", "RegistrationName", c.emisor.razon_social)
    _sub(
        pts,
        "cbc",
        "CompanyID",
        c.emisor.ruc,
        schemeID="6",  # guía p. 39: el emisor siempre es RUC (6)
        schemeName="SUNAT:Identificador de Documento de Identidad",
        schemeAgencyName="PE:SUNAT",
        schemeURI="urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo06",
    )
    _sub(_sub(pts, "cac", "RegistrationAddress"), "cbc", "AddressTypeCode", c.emisor.codigo_establecimiento)
    _sub(_sub(pts, "cac", "TaxScheme"), "cbc", "ID", "-")

    # Adquirente (guía p. 40-41).
    cliente = _sub(_sub(raiz, "cac", "AccountingCustomerParty"), "cac", "Party")
    ptc = _sub(cliente, "cac", "PartyTaxScheme")
    _sub(ptc, "cbc", "RegistrationName", c.adquirente.nombre)
    _sub(
        ptc,
        "cbc",
        "CompanyID",
        c.adquirente.numero_documento,
        schemeID=c.adquirente.tipo_documento.value,
        schemeName="SUNAT:Identificador de Documento de Identidad",
        schemeAgencyName="PE:SUNAT",
        schemeURI="urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo06",
    )
    _sub(_sub(ptc, "cac", "TaxScheme"), "cbc", "ID", "-")

    # Impuestos de cabecera (guía p. 44-49).
    tt = _sub(raiz, "cac", "TaxTotal")
    _monto(tt, "TaxAmount", totales.total_igv, m)
    for afectacion, base in totales.base_por_afectacion.items():
        sub = _sub(tt, "cac", "TaxSubtotal")
        _monto(sub, "TaxableAmount", base, m)
        _monto(sub, "TaxAmount", totales.igv_por_afectacion[afectacion], m)
        _categoria(sub, afectacion, None)

    # Totales (guía p. 54-56).
    lmt = _sub(raiz, "cac", "LegalMonetaryTotal")
    _monto(lmt, "LineExtensionAmount", totales.valor_venta, m)
    _monto(lmt, "TaxInclusiveAmount", totales.precio_venta, m)
    _monto(lmt, "PayableAmount", totales.importe_total, m)

    # Líneas (guía p. 56-71).
    for i, lc in enumerate(totales.lineas, start=1):
        ln = _sub(raiz, "cac", "InvoiceLine")
        _sub(ln, "cbc", "ID", str(i))
        _sub(
            ln,
            "cbc",
            "InvoicedQuantity",
            _n10(lc.linea.cantidad),
            unitCode=lc.linea.unidad,
            unitCodeListID="UN/ECE rec 20",
            unitCodeListAgencyName="United Nations Economic Commission for Europe",
        )
        _monto(ln, "LineExtensionAmount", lc.valor_venta, m)
        acp = _sub(_sub(ln, "cac", "PricingReference"), "cac", "AlternativeConditionPrice")
        _sub(acp, "cbc", "PriceAmount", _n10(lc.precio_unitario), currencyID=m)
        _sub(acp, "cbc", "PriceTypeCode", "01")  # guía p. 58-59: 01 = precio unitario
        ltt = _sub(ln, "cac", "TaxTotal")
        _monto(ltt, "TaxAmount", lc.igv, m)
        lsub = _sub(ltt, "cac", "TaxSubtotal")
        _monto(lsub, "TaxableAmount", lc.valor_venta, m)
        _monto(lsub, "TaxAmount", lc.igv, m)
        _categoria(lsub, lc.linea.afectacion, f"{lc.porcentaje:.2f}")
        item = _sub(ln, "cac", "Item")
        _sub(item, "cbc", "Description", lc.linea.descripcion)
        if lc.linea.codigo:
            _sub(_sub(item, "cac", "SellersItemIdentification"), "cbc", "ID", lc.linea.codigo)
        _sub(_sub(ln, "cac", "Price"), "cbc", "PriceAmount", _n10(lc.linea.valor_unitario), currencyID=m)

    return etree.tostring(raiz, xml_declaration=True, encoding="UTF-8")


def _n10(valor) -> str:
    """n(12,10): hasta 10 decimales, sin ceros sobrantes pero al menos 2."""
    texto = f"{valor:.10f}".rstrip("0")
    entero, _, dec = texto.partition(".")
    return f"{entero}.{dec.ljust(2, '0')}"


def _categoria(padre, afectacion, porcentaje: str | None) -> None:
    """TaxCategory según el ejemplo de la guía p. 23 (catálogos 05 y 07)."""
    codigo, nombre, internacional, categoria = TRIBUTO_POR_AFECTACION[afectacion]
    cat = _sub(padre, "cac", "TaxCategory")
    _sub(
        cat,
        "cbc",
        "ID",
        categoria,
        schemeID="UN/ECE 5305",
        schemeName="Tax Category Identifier",
        schemeAgencyName="United Nations Economic Commission for Europe",
    )
    if porcentaje is not None:
        _sub(cat, "cbc", "Percent", porcentaje)
        _sub(
            cat,
            "cbc",
            "TaxExemptionReasonCode",
            afectacion.value,
            listAgencyName="PE:SUNAT",
            listName="SUNAT:Codigo de Tipo de Afectación del IGV",
            listURI="urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo07",
        )
    ts = _sub(cat, "cac", "TaxScheme")
    _sub(
        ts,
        "cbc",
        "ID",
        codigo,
        schemeID="UN/ECE 5153",
        schemeName="Tax Scheme Identifier",
        schemeAgencyName="United Nations Economic Commission for Europe",
    )
    _sub(ts, "cbc", "Name", nombre)
    _sub(ts, "cbc", "TaxTypeCode", internacional)
