"""Configuración por variables de entorno (Twelve-Factor).

Ningún secreto tiene valor por defecto: si falta, el proceso no arranca.
"""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NUCLEO_", env_file=".env", extra="ignore")

    # Conexión de la aplicación: rol sin BYPASSRLS y sin ser dueño de tablas (T-12).
    database_url: SecretStr

    # JWT de acceso. Clave de al menos 32 bytes; lista cerrada de algoritmos (ASVS V9.1.2).
    jwt_clave: SecretStr = Field(min_length=32)
    jwt_emisor: str = "ninjatech-nucleo"
    jwt_audiencia: str = "ninjatech-nucleo-api"
    jwt_minutos_acceso: int = 15
    jwt_minutos_preautenticacion: int = 5

    # Duración absoluta de una sesión, tras la cual hay que volver a entrar (ASVS V7.3.2).
    sesion_horas_maximas: int = 12
    # Inactividad: si no se refresca en este tiempo, la sesión muere (ASVS V7.3.1).
    sesion_minutos_inactividad: int = 60
    # Ventana tras reautenticarse en la que se permiten operaciones sensibles (V7.5.3).
    reautenticacion_minutos: int = 5

    # Freno contra fuerza bruta por cuenta (clave y código MFA juntos).
    intentos_maximos: int = 5
    minutos_de_bloqueo: int = 15

    # Clave Fernet (base64 de 32 bytes) para cifrar el secreto TOTP en la base.
    clave_cifrado_mfa: SecretStr

    # Vigencia del enlace de activación que genera el administrador al invitar.
    horas_vigencia_invitacion: int = 72

    # Nombre emitido en la app autenticadora.
    mfa_emisor: str = "Ninja Tech"

    # TODO(MARK): acceso de soporte de emergencia sin aprobación del cliente.
    # No decidido (T-13, sección 13). Apagado y sin implementar.
    soporte_acceso_emergencia: bool = False
    # TODO(MARK): segundo aprobador para el acceso de soporte. No decidido. Uno solo por ahora.
    soporte_aprobadores_requeridos: int = 1
    # Decidido por Mark el 19 dic 2026: máximo 8 horas, renovable.
    soporte_horas_maximas: int = 8


@lru_cache
def configuracion() -> Configuracion:
    return Configuracion()  # type: ignore[call-arg]
