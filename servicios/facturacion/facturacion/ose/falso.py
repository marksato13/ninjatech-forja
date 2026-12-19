"""OSE falso para pruebas y desarrollo. Nunca habla con un servicio real.

Se le programa una cola de comportamientos; cada envío consume uno. Los códigos
los fija la prueba: este adaptador no inventa significado para ningún código.
"""

import io
import zipfile
from collections import deque
from dataclasses import dataclass, field

from lxml import etree

from ..firma import FirmanteXMLDSig, verificar_firma
from ..ubl import NS, parsear
from .base import ErrorConexionOSE, ExcepcionOSE, RespuestaOSE

NS_AR = "urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"


@dataclass
class Comportamiento:
    """tipo: 'cdr' | 'excepcion' | 'caer' | 'procesar_y_caer'."""

    tipo: str = "cdr"
    codigo: int = 0
    descripcion: str = "Aceptado (OSE falso)"
    notas: tuple[str, ...] = ()


@dataclass
class Recibido:
    nombre_zip: str
    xml: bytes
    firma_valida: bool


@dataclass
class OSEFalso:
    firmante_cdr: FirmanteXMLDSig
    cola: deque = field(default_factory=deque)
    recibidos: list[Recibido] = field(default_factory=list)
    cdrs: dict[tuple[str, str, str, int], bytes] = field(default_factory=dict)
    consultas: int = 0

    def programar(self, *comportamientos: Comportamiento) -> None:
        self.cola.extend(comportamientos)

    def enviar_comprobante(self, nombre_zip: str, zip_bytes: bytes) -> RespuestaOSE:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            (nombre_xml,) = zf.namelist()
            xml = zf.read(nombre_xml)
        if nombre_xml[:-4] != nombre_zip[:-4]:
            raise AssertionError("El XML y el ZIP deben llamarse igual (manual SEE p. 10)")
        self.recibidos.append(Recibido(nombre_zip, xml, verificar_firma(xml)))
        c = self.cola.popleft() if self.cola else Comportamiento()
        if c.tipo == "caer":
            raise ErrorConexionOSE("OSE falso sin respuesta")
        if c.tipo == "excepcion":
            return RespuestaOSE(excepcion=ExcepcionOSE(c.codigo, c.descripcion))
        base = nombre_xml[:-4]
        cdr = self._cdr(base, xml, c)
        ruc, tipo, serie, numero = base.split("-")
        self.cdrs[(ruc, tipo, serie, int(numero))] = cdr
        if c.tipo == "procesar_y_caer":
            raise ErrorConexionOSE("OSE falso procesó pero la respuesta se perdió")
        return RespuestaOSE(cdr_zip=cdr)

    def consultar_cdr(self, ruc: str, tipo: str, serie: str, numero: int):
        self.consultas += 1
        cdr = self.cdrs.get((ruc, tipo, serie, numero))
        return RespuestaOSE(cdr_zip=cdr) if cdr else None

    def _cdr(self, base: str, xml: bytes, c: Comportamiento) -> bytes:
        doc_id = parsear(xml).findtext(f"{{{NS['cbc']}}}ID")
        nsmap = {None: NS_AR, "cac": NS["cac"], "cbc": NS["cbc"], "ext": NS["ext"], "ds": NS["ds"]}
        raiz = etree.Element(f"{{{NS_AR}}}ApplicationResponse", nsmap=nsmap)
        ext = etree.SubElement(etree.SubElement(raiz, f"{{{NS['ext']}}}UBLExtensions"), f"{{{NS['ext']}}}UBLExtension")
        etree.SubElement(ext, f"{{{NS['ext']}}}ExtensionContent")
        etree.SubElement(raiz, f"{{{NS['cbc']}}}UBLVersionID").text = "2.0"
        for nota in c.notas:
            etree.SubElement(raiz, f"{{{NS['cbc']}}}Note").text = nota
        dr = etree.SubElement(raiz, f"{{{NS['cac']}}}DocumentResponse")
        resp = etree.SubElement(dr, f"{{{NS['cac']}}}Response")
        etree.SubElement(resp, f"{{{NS['cbc']}}}ReferenceID").text = doc_id
        etree.SubElement(resp, f"{{{NS['cbc']}}}ResponseCode").text = str(c.codigo)
        etree.SubElement(resp, f"{{{NS['cbc']}}}Description").text = c.descripcion
        ref = etree.SubElement(dr, f"{{{NS['cac']}}}DocumentReference")
        etree.SubElement(ref, f"{{{NS['cbc']}}}ID").text = doc_id
        firmado = self.firmante_cdr.firmar(etree.tostring(raiz, xml_declaration=True, encoding="UTF-8"))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr(f"R-{base}.xml", firmado)
        return buffer.getvalue()
