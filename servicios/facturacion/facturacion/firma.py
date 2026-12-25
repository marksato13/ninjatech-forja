"""Firma XMLDSig enveloped del comprobante.

Reglas del Manual del programador SEE (SUNAT, 2021), p. 26-28 y 47:
- certificado X.509 v3 con clave privada de al menos 1024 bits;
- la firma va en ext:UBLExtension/ext:ExtensionContent y firma el documento completo
  (Reference URI="" con transformación enveloped-signature);
- canonicalización C14N 20010315 (la del ejemplo de CDR del manual);
- después de firmar no se puede modificar el documento.
El manual solo muestra RSA-SHA1 en su ejemplo. El algoritmo es configurable y se
confirma con el OSE elegido.
"""

import base64
from dataclasses import dataclass
from typing import Literal, Protocol

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from lxml import etree

from .ubl import ID_FIRMA, NS, parsear

DS = NS["ds"]
C14N = "http://www.w3.org/TR/2001/REC-xml-c14n-20010315"
ENVELOPED = "http://www.w3.org/2000/09/xmldsig#enveloped-signature"
ALGORITMOS = {
    "sha1": (
        "http://www.w3.org/2000/09/xmldsig#rsa-sha1",
        "http://www.w3.org/2000/09/xmldsig#sha1",
        hashes.SHA1,
    ),
    "sha256": (
        "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256",
        "http://www.w3.org/2001/04/xmlenc#sha256",
        hashes.SHA256,
    ),
}
Algoritmo = Literal["sha1", "sha256"]


class ErrorFirma(Exception):
    pass


class Firmante(Protocol):
    def firmar(self, xml: bytes) -> bytes: ...


def _c14n(el) -> bytes:
    return etree.tostring(el, method="c14n", exclusive=False, with_comments=False)


def _digest(datos: bytes, algoritmo: Algoritmo) -> bytes:
    h = hashes.Hash(ALGORITMOS[algoritmo][2]())
    h.update(datos)
    return h.finalize()


@dataclass(frozen=True)
class CertificadoFirma:
    certificado: x509.Certificate
    clave: rsa.RSAPrivateKey

    @classmethod
    def desde_pem(cls, cert_pem: bytes, clave_pem: bytes, password: bytes | None = None):
        cert = x509.load_pem_x509_certificate(cert_pem)
        clave = serialization.load_pem_private_key(clave_pem, password=password)
        if not isinstance(clave, rsa.RSAPrivateKey):
            raise ErrorFirma("La clave privada debe ser RSA")
        if clave.key_size < 1024:
            raise ErrorFirma("La clave privada debe tener al menos 1024 bits (manual SEE p. 26)")
        if cert.version != x509.Version.v3:
            raise ErrorFirma("El certificado debe ser X.509 v3 (manual SEE p. 26)")
        if cert.public_key().public_numbers() != clave.public_key().public_numbers():
            raise ErrorFirma("El certificado no corresponde a la clave privada")
        return cls(cert, clave)


class FirmanteXMLDSig:
    def __init__(self, certificado: CertificadoFirma, algoritmo: Algoritmo = "sha256"):
        if algoritmo not in ALGORITMOS:
            raise ErrorFirma(f"Algoritmo no soportado: {algoritmo}")
        self.certificado = certificado
        self.algoritmo = algoritmo

    def firmar(self, xml: bytes) -> bytes:
        raiz = parsear(xml)
        hueco = raiz.find(f".//{{{NS['ext']}}}ExtensionContent")
        if hueco is None or len(hueco):
            raise ErrorFirma("El XML no tiene un ext:ExtensionContent vacío para la firma")
        metodo_firma, metodo_digest, _ = ALGORITMOS[self.algoritmo]

        # Digest del documento completo. Con la transformación enveloped la firma
        # se excluye, y aquí todavía no existe.
        digest = base64.b64encode(_digest(_c14n(raiz), self.algoritmo)).decode()

        firma = etree.SubElement(hueco, f"{{{DS}}}Signature", Id=ID_FIRMA)
        si = etree.SubElement(firma, f"{{{DS}}}SignedInfo")
        etree.SubElement(si, f"{{{DS}}}CanonicalizationMethod", Algorithm=C14N)
        etree.SubElement(si, f"{{{DS}}}SignatureMethod", Algorithm=metodo_firma)
        ref = etree.SubElement(si, f"{{{DS}}}Reference", URI="")
        tr = etree.SubElement(ref, f"{{{DS}}}Transforms")
        etree.SubElement(tr, f"{{{DS}}}Transform", Algorithm=ENVELOPED)
        etree.SubElement(ref, f"{{{DS}}}DigestMethod", Algorithm=metodo_digest)
        etree.SubElement(ref, f"{{{DS}}}DigestValue").text = digest

        # SignedInfo se canonicaliza ya dentro del documento: C14N inclusiva
        # hereda los namespaces del contexto.
        valor = self.certificado.clave.sign(_c14n(si), padding.PKCS1v15(), ALGORITMOS[self.algoritmo][2]())
        etree.SubElement(firma, f"{{{DS}}}SignatureValue").text = base64.b64encode(valor).decode()
        ki = etree.SubElement(firma, f"{{{DS}}}KeyInfo")
        der = self.certificado.certificado.public_bytes(serialization.Encoding.DER)
        etree.SubElement(etree.SubElement(ki, f"{{{DS}}}X509Data"), f"{{{DS}}}X509Certificate").text = base64.b64encode(
            der
        ).decode()
        return etree.tostring(raiz, xml_declaration=True, encoding="UTF-8")


def verificar_firma(xml_firmado: bytes) -> bool:
    """Verifica digest y valor de firma con el certificado incluido en KeyInfo.

    Sirve para pruebas y para comprobar un XML antes de reenviarlo; no valida la
    cadena de confianza del certificado.
    """
    try:
        raiz = parsear(xml_firmado)
    except etree.XMLSyntaxError:
        return False
    firma = raiz.find(f".//{{{DS}}}Signature")
    if firma is None:
        return False
    si = firma.find(f"{{{DS}}}SignedInfo")
    metodo = si.find(f"{{{DS}}}SignatureMethod").get("Algorithm")
    algoritmo = next((k for k, v in ALGORITMOS.items() if v[0] == metodo), None)
    if algoritmo is None:
        return False
    digest_esperado = base64.b64decode(si.find(f".//{{{DS}}}DigestValue").text)
    valor = base64.b64decode(firma.find(f"{{{DS}}}SignatureValue").text)
    der = base64.b64decode(firma.find(f".//{{{DS}}}X509Certificate").text)
    cert = x509.load_der_x509_certificate(der)

    si_c14n = _c14n(si)
    padre = firma.getparent()
    padre.remove(firma)  # transformación enveloped
    if _digest(_c14n(raiz), algoritmo) != digest_esperado:
        return False
    try:
        cert.public_key().verify(valor, si_c14n, padding.PKCS1v15(), ALGORITMOS[algoritmo][2]())
    except Exception:  # noqa: BLE001
        return False
    return True
