"""Lectura y clasificación de la respuesta del OSE.

Manual del programador SEE (SUNAT, 2021):
- p. 24 y anexo 1: el CDR es un ApplicationResponse UBL firmado, dentro de un ZIP
  con un archivo R-<nombre enviado>.xml (p. 22-23);
- p. 44: cac:Response/cbc:ResponseCode y cbc:Description; "0" es aceptado;
- p. 42: observaciones en cbc:Note con formato "<código>-<descripción>";
- p. 45: el comprobante respondido va en cac:DocumentReference/cbc:ID;
- p. 29: rangos de códigos
    0100-0999 excepciones de SUNAT,
    1000-1999 excepciones del contribuyente (formato y estructura),
    2000-3999 errores que generan rechazo,
    4000 en adelante observaciones;
  las excepciones llegan como SOAP fault, sin CDR.
"""

import io
import re
import zipfile
from dataclasses import dataclass, field
from enum import StrEnum

from lxml import etree

from .firma import verificar_firma
from .ubl import parsear

TAMANO_MAXIMO_CDR = 10 * 1024 * 1024  # protege contra un ZIP inflado


class EstadoComprobante(StrEnum):
    PENDIENTE_ENVIO = "pendiente_envio"
    PENDIENTE_REENVIO = "pendiente_reenvio"  # excepción del OSE/SUNAT o sin conexión
    PENDIENTE_RESUMEN = "pendiente_resumen"  # boleta que irá en resumen diario
    ACEPTADO = "aceptado"
    ACEPTADO_CON_OBSERVACIONES = "aceptado_con_observaciones"
    RECHAZADO = "rechazado"  # 2000-3999: no vale, se corrige y se emite de nuevo
    ERROR_FORMATO = "error_formato"  # 1000-1999: sin CDR, hay que corregir el XML
    FUERA_DE_PLAZO = "fuera_de_plazo"  # pasó el plazo de envío (RS 117-2017 art. 15.1)


class CDRInvalido(Exception):
    pass


def clasificar_codigo(codigo: int) -> EstadoComprobante:
    if codigo == 0:
        return EstadoComprobante.ACEPTADO
    if 100 <= codigo <= 999:
        return EstadoComprobante.PENDIENTE_REENVIO
    if 1000 <= codigo <= 1999:
        return EstadoComprobante.ERROR_FORMATO
    if 2000 <= codigo <= 3999:
        return EstadoComprobante.RECHAZADO
    if codigo >= 4000:
        return EstadoComprobante.ACEPTADO_CON_OBSERVACIONES
    raise CDRInvalido(f"Código de respuesta fuera de los rangos del manual: {codigo}")


@dataclass(frozen=True)
class Observacion:
    codigo: str
    descripcion: str


@dataclass(frozen=True)
class LecturaCDR:
    estado: EstadoComprobante
    codigo: int
    descripcion: str
    documento: str
    observaciones: tuple[Observacion, ...] = field(default_factory=tuple)
    firma_valida: bool = False
    xml: bytes = b""


def _texto(raiz, ruta: str) -> str | None:
    hallado = raiz.xpath(ruta)
    return hallado[0].text.strip() if hallado and hallado[0].text else None


def leer_cdr(cdr_zip: bytes, nombre_enviado: str) -> LecturaCDR:
    try:
        with zipfile.ZipFile(io.BytesIO(cdr_zip)) as zf:
            nombres = [n for n in zf.namelist() if n.lower().endswith(".xml")]
            esperado = f"R-{nombre_enviado}.xml"
            elegido = next((n for n in nombres if n.split("/")[-1] == esperado), None)
            if elegido is None:
                raise CDRInvalido(f"El ZIP no trae {esperado}")
            if zf.getinfo(elegido).file_size > TAMANO_MAXIMO_CDR:
                raise CDRInvalido("El CDR supera el tamaño máximo")
            xml = zf.read(elegido)
    except zipfile.BadZipFile as exc:
        raise CDRInvalido("La respuesta no es un ZIP válido") from exc
    try:
        raiz = parsear(xml)
    except etree.XMLSyntaxError as exc:
        raise CDRInvalido("El CDR no es XML válido") from exc
    if etree.QName(raiz).localname != "ApplicationResponse":
        raise CDRInvalido("El CDR no es un ApplicationResponse")
    codigo_txt = _texto(raiz, "//*[local-name()='Response']/*[local-name()='ResponseCode']")
    if codigo_txt is None or not codigo_txt.isdigit():
        raise CDRInvalido("El CDR no trae ResponseCode numérico")
    codigo = int(codigo_txt)
    descripcion = _texto(raiz, "//*[local-name()='Response']/*[local-name()='Description']") or ""
    documento = _texto(raiz, "//*[local-name()='DocumentReference']/*[local-name()='ID']") or ""
    observaciones = []
    for nota in raiz.xpath("/*/*[local-name()='Note']"):
        m = re.match(r"^\s*(\d+)\s*-\s*(.*)$", nota.text or "", re.S)
        if m:
            observaciones.append(Observacion(m.group(1), m.group(2).strip()))
    estado = clasificar_codigo(codigo)
    if estado == EstadoComprobante.ACEPTADO and observaciones:
        estado = EstadoComprobante.ACEPTADO_CON_OBSERVACIONES
    return LecturaCDR(
        estado=estado,
        codigo=codigo,
        descripcion=descripcion,
        documento=documento,
        observaciones=tuple(observaciones),
        firma_valida=verificar_firma(xml),
        xml=xml,
    )
