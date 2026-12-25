"""Nombre de archivo y ZIP de envío.

Manual del programador SEE, p. 6-7 y 10: RUC-TT-SERIE-CORRELATIVO, el ZIP contiene
un solo XML y los nombres coinciden salvo la extensión.
Ejemplo del manual: 20100066603-01-F001-1.ZIP
"""

import io
import zipfile

from .dominio import Comprobante


def nombre_base(comprobante: Comprobante) -> str:
    return f"{comprobante.emisor.ruc}-{comprobante.tipo.value}-{comprobante.serie}-{int(comprobante.correlativo)}"


def empaquetar(nombre: str, xml: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{nombre}.xml", xml)
    return buffer.getvalue()
