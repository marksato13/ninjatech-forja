"""Configuración propia del CRM. Lo que falte o se contradiga impide arrancar."""

from functools import lru_cache
from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

from pydantic import EmailStr, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CRM_", env_file=".env", extra="ignore")

    url_web: str
    remitente: EmailStr
    smtp_servidor: str = ""
    smtp_puerto: int = 587
    smtp_usuario: str = ""
    smtp_clave: SecretStr = SecretStr("")
    # Solo para probar: los correos quedan aquí y no salen a nadie.
    carpeta_correos: Path | None = None

    webhook_url: str = ""
    webhook_secreto: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def _coherente(self) -> Self:
        if bool(self.smtp_servidor) == bool(self.carpeta_correos):
            raise ValueError("Defina CRM_SMTP_SERVIDOR o CRM_CARPETA_CORREOS, y solo uno")
        if self.webhook_url:
            u = urlsplit(self.webhook_url)
            if u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost"):
                raise ValueError("CRM_WEBHOOK_URL lleva datos de contactos: tiene que ser https")
            if len(self.webhook_secreto.get_secret_value()) < 32:
                raise ValueError("CRM_WEBHOOK_SECRETO necesita 32 caracteres o más")
        return self


@lru_cache
def configuracion() -> Configuracion:
    return Configuracion()  # type: ignore[call-arg]
