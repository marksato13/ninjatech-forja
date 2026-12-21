"""Claves, MFA (TOTP) y tokens JWT.

- Claves con Argon2id.
- MFA TOTP con secreto cifrado en la base y protección contra reuso del código.
- JWT HS256 con lista cerrada de algoritmos, emisor, audiencia y tipo verificados
  (ASVS V9.1.1 a V9.2.3).
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet

from nucleo.config import configuracion

_hasher = PasswordHasher()
# Hash de relleno para que un correo inexistente tarde lo mismo que una clave mala.
_HASH_DE_RELLENO = _hasher.hash(secrets.token_urlsafe(16))

ALGORITMOS_PERMITIDOS = ["HS256"]
LARGO_MINIMO_CLAVE = 12


def hashear_clave(clave: str) -> str:
    return _hasher.hash(clave)


def verificar_clave(clave_hash: str | None, clave: str) -> bool:
    try:
        return _hasher.verify(clave_hash or _HASH_DE_RELLENO, clave) and clave_hash is not None
    except (VerificationError, InvalidHashError):
        return False


# ---- MFA ---------------------------------------------------------------


def _fernet() -> Fernet:
    return Fernet(configuracion().clave_cifrado_mfa.get_secret_value().encode())


def nuevo_secreto_mfa() -> str:
    return pyotp.random_base32()


def cifrar_secreto(secreto: str) -> str:
    return _fernet().encrypt(secreto.encode()).decode()


def descifrar_secreto(cifrado: str) -> str:
    return _fernet().decrypt(cifrado.encode()).decode()


def uri_de_inscripcion(secreto: str, correo: str) -> str:
    return pyotp.TOTP(secreto).provisioning_uri(name=correo, issuer_name=configuracion().mfa_emisor)


def reloj_totp() -> datetime:
    """Hora con la que se evalúan los códigos. Las pruebas la sustituyen."""
    return datetime.now(UTC)


def verificar_codigo_mfa(secreto: str, codigo: str, ultimo_paso: int | None) -> int | None:
    """Devuelve el paso de tiempo usado si el código vale, o None.

    Acepta un paso de desfase y rechaza un código ya usado (paso <= último).
    """
    totp = pyotp.TOTP(secreto)
    paso_actual = totp.timecode(reloj_totp())
    for desfase in (0, -1, 1):
        paso = paso_actual + desfase
        if ultimo_paso is not None and paso <= ultimo_paso:
            continue
        if secrets.compare_digest(totp.generate_otp(paso), codigo):
            return paso
    return None


# ---- Tokens ------------------------------------------------------------


def _firmar(datos: dict, minutos: int) -> str:
    cfg = configuracion()
    ahora = datetime.now(UTC)
    datos = {
        **datos,
        "iss": cfg.jwt_emisor,
        "aud": cfg.jwt_audiencia,
        "iat": ahora,
        "nbf": ahora,
        "exp": ahora + timedelta(minutes=minutos),
    }
    return jwt.encode(datos, cfg.jwt_clave.get_secret_value(), algorithm="HS256")


def token_de_preautenticacion(usuario_id: UUID) -> str:
    """Solo sirve para inscribir o verificar MFA. No da acceso a la API."""
    return _firmar({"sub": str(usuario_id), "typ": "preauth"}, configuracion().jwt_minutos_preautenticacion)


def token_de_acceso(usuario_id: UUID, sesion_id: UUID) -> str:
    """El token lleva usuario y sesión, no permisos: los permisos se resuelven en
    el servidor en cada petición, para que un cambio rija al instante (V8.3.2)."""
    return _firmar({"sub": str(usuario_id), "sid": str(sesion_id), "typ": "access"}, configuracion().jwt_minutos_acceso)


def leer_token(token: str, tipo: str) -> dict | None:
    cfg = configuracion()
    try:
        datos = jwt.decode(
            token,
            cfg.jwt_clave.get_secret_value(),
            algorithms=ALGORITMOS_PERMITIDOS,
            audience=cfg.jwt_audiencia,
            issuer=cfg.jwt_emisor,
            options={"require": ["exp", "nbf", "iat", "sub", "typ", "aud", "iss"]},
        )
    except jwt.PyJWTError:
        return None
    if datos.get("typ") != tipo:
        return None
    return datos


# ---- Activación --------------------------------------------------------


def nuevo_token_de_activacion() -> tuple[str, str]:
    """Token de 256 bits para el enlace de activación, y su hash para guardar."""
    token = secrets.token_urlsafe(32)
    return token, hash_de_token(token)


def hash_de_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
