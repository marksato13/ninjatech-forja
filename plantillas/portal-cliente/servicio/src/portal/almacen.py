"""Dónde viven los archivos. Una sola puerta: cambiar a S3 o R2 es cambiar esta clase.

La clave sale de ids, nunca del nombre que manda el usuario.
"""

from functools import lru_cache
from pathlib import Path
from uuid import UUID

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfiguracionPortal(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTAL_", env_file=".env", extra="ignore")

    carpeta_archivos: Path
    archivo_maximo_mb: int = Field(default=10, ge=1, le=100)


@lru_cache
def configuracion_portal() -> ConfiguracionPortal:
    return ConfiguracionPortal()  # type: ignore[call-arg]


class AlmacenLocal:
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


@lru_cache
def almacen() -> AlmacenLocal:
    return AlmacenLocal(configuracion_portal().carpeta_archivos)
