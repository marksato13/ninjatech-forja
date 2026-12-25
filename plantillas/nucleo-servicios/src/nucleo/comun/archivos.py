"""Archivos que sube una persona: qué se admite y dónde se guardan.

El nombre que manda el usuario se limpia y solo se muestra. La ruta sale de ids.
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse

_OFFICE = "application/vnd.openxmlformats-officedocument."
# Extensión -> (tipo que se sirve, primeros bytes que debe tener el archivo).
TIPOS: dict[str, tuple[str, bytes]] = {
    "pdf": ("application/pdf", b"%PDF-"),
    "png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    "jpg": ("image/jpeg", b"\xff\xd8\xff"),
    "jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    "docx": (_OFFICE + "wordprocessingml.document", b"PK\x03\x04"),
    "xlsx": (_OFFICE + "spreadsheetml.sheet", b"PK\x03\x04"),
}


@dataclass(frozen=True)
class ArchivoRecibido:
    nombre: str
    tipo: str
    contenido: bytes

    @property
    def tamano(self) -> int:
        return len(self.contenido)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.contenido).hexdigest()


def _nombre_limpio(nombre: str | None) -> tuple[str, str]:
    base = re.split(r"[\\/]", nombre or "")[-1]
    base = "".join(c for c in base if c.isprintable()).strip()
    extension = base.rpartition(".")[2].lower()
    if extension not in TIPOS or len(base) <= len(extension) + 1:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Tipo de archivo no admitido. Use PDF, Word, Excel, PNG o JPG"
        )
    return base[-200:], extension


def recibir(archivo: UploadFile, maximo_mb: int) -> ArchivoRecibido:
    """Lee el archivo y rechaza el que pesa de más o no es lo que su extensión dice."""
    nombre, extension = _nombre_limpio(archivo.filename)
    tipo, firma = TIPOS[extension]
    maximo = maximo_mb * 1024 * 1024
    contenido = archivo.file.read(maximo + 1)
    if len(contenido) > maximo:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, f"El archivo pasa de {maximo_mb} MB")
    if not contenido.startswith(firma):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"El contenido no corresponde a un archivo .{extension}"
        )
    return ArchivoRecibido(nombre, tipo, contenido)


class AlmacenLocal:
    """Una sola puerta: cambiar a S3 o R2 es cambiar esta clase."""

    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz

    def ruta(self, organizacion: UUID, documento: UUID) -> Path:
        return self.raiz / "orgs" / str(organizacion) / "documentos" / str(documento)

    def guardar(self, organizacion: UUID, documento: UUID, contenido: bytes) -> None:
        destino = self.ruta(organizacion, documento)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("xb") as f:
            f.write(contenido)

    def quitar(self, organizacion: UUID, documento: UUID) -> None:
        self.ruta(organizacion, documento).unlink(missing_ok=True)

    def entregar(self, organizacion: UUID, documento: UUID, *, nombre: str, tipo: str) -> FileResponse:
        """Siempre como descarga, nunca abierto dentro del sistema."""
        ruta = self.ruta(organizacion, documento)
        if not ruta.is_file():
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "El archivo no está disponible ahora")
        return FileResponse(
            ruta,
            media_type=tipo,
            filename=nombre,
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
        )
