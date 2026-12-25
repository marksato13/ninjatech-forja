"""Configuración de la intranet. Lo que falta detiene el arranque; nada se adivina."""

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCALES = {"localhost", "127.0.0.1"}


def exigir_https(url: str) -> str:
    """HTTPS siempre, salvo en el propio equipo durante el desarrollo."""
    partes = urlsplit(url)
    if partes.scheme != "https" and not (partes.scheme == "http" and partes.hostname in LOCALES):
        raise ValueError(f"Se necesita una dirección HTTPS: {url}")
    return url


class ConfiguracionIntranet(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INTRANET_", env_file=".env", extra="ignore")

    # La imprime `python -m intranet.instalar`.
    organizacion_id: UUID
    carpeta_archivos: Path
    archivo_maximo_mb: int = Field(default=10, ge=1, le=100)

    # Directorio de la empresa. El emisor debe ser el de esa empresa y no uno compartido:
    #   Google:    https://accounts.google.com
    #   Microsoft: https://login.microsoftonline.com/<id del inquilino>/v2.0
    sso_emisor: str
    sso_cliente_id: str = Field(min_length=1)
    sso_cliente_secreto: SecretStr = Field(min_length=1)
    # La misma que se registra en el directorio: https://<intranet>/entrar/volver
    sso_url_de_vuelta: str
    # Dominios de correo de la empresa, separados por comas.
    sso_dominios: str = Field(min_length=3)
    # Una operación sensible exige que acabe de escribir su clave (`auth_time`). Google no deja
    # pedirla de nuevo: con `true` basta con que vuelva a pasar por su cuenta. Es una rebaja.
    sso_aceptar_sin_repetir_clave: bool = False

    _https = field_validator("sso_emisor", "sso_url_de_vuelta")(exigir_https)

    @field_validator("sso_emisor")
    @classmethod
    def _de_una_sola_empresa(cls, v: str) -> str:
        if any(parte in {"common", "organizations", "consumers"} for parte in urlsplit(v).path.split("/")):
            raise ValueError("Use el emisor del inquilino de la empresa, no uno compartido")
        return v

    @property
    def dominios(self) -> frozenset[str]:
        return frozenset(d.strip().lower() for d in self.sso_dominios.split(",") if d.strip())


@lru_cache
def configuracion() -> ConfiguracionIntranet:
    return ConfiguracionIntranet()  # type: ignore[call-arg]
