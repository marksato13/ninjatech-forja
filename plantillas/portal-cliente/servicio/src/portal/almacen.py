"""Dónde guarda el portal sus archivos."""

from functools import lru_cache
from pathlib import Path

from nucleo.comun.archivos import AlmacenLocal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfiguracionPortal(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTAL_", env_file=".env", extra="ignore")

    carpeta_archivos: Path
    archivo_maximo_mb: int = Field(default=10, ge=1, le=100)


@lru_cache
def configuracion_portal() -> ConfiguracionPortal:
    return ConfiguracionPortal()  # type: ignore[call-arg]


@lru_cache
def almacen() -> AlmacenLocal:
    return AlmacenLocal(configuracion_portal().carpeta_archivos)
