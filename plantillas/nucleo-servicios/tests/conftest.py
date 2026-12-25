"""Las pruebas corren con el rol de la aplicación (app_request), el mismo camino
de conexión que producción. Una conexión privilegiada podría hacer que una
política rota parezca correcta (T-12, sección Pruebas).

La base la deja lista scripts/preparar_bd_pruebas.sh.
"""

import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from cryptography.fernet import Fernet

# Valores solo de prueba. Se fijan antes de importar la aplicación.
os.environ.setdefault(
    "NUCLEO_DATABASE_URL", "postgresql+psycopg://app_request:clave_app_pruebas@localhost:5432/nucleo_pruebas"
)
os.environ.setdefault(
    "NUCLEO_DATABASE_URL_MIGRACIONES",
    "postgresql+psycopg://app_owner:clave_owner_pruebas@localhost:5432/nucleo_pruebas",
)
os.environ.setdefault("NUCLEO_JWT_CLAVE", secrets.token_urlsafe(48))
os.environ.setdefault("NUCLEO_CLAVE_CIFRADO_MFA", Fernet.generate_key().decode())

import pyotp  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from nucleo.app import app  # noqa: E402
from nucleo.auth import seguridad  # noqa: E402
from nucleo.auth.seguridad import hashear_clave  # noqa: E402
from nucleo.db import transaccion  # noqa: E402

CLAVE = "clave-de-prueba-larga-123"
_PESOS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def ruc_aleatorio() -> str:
    """RUC con dígito verificador válido (prefijo 20, persona jurídica)."""
    base = "20" + "".join(secrets.choice("0123456789") for _ in range(8))
    v = 11 - sum(int(d) * p for d, p in zip(base, _PESOS, strict=True)) % 11
    return base + str({10: 0, 11: 1}.get(v, v))


def correo_aleatorio(prefijo: str = "u") -> str:
    return f"{prefijo}-{uuid.uuid4().hex[:10]}@ejemplo.pe"


@pytest.fixture(scope="session")
def cliente_http() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def motor_dueno():
    """Solo para comprobar lo que la app no puede ver (bitácora) y el disparador de auditoría."""
    motor = create_engine(os.environ["NUCLEO_DATABASE_URL_MIGRACIONES"])
    yield motor
    motor.dispose()


class RelojTotp:
    """Reloj falso para los códigos TOTP: avanza 30 s por código pedido.

    El servidor rechaza reusar un paso, y en una prueba rápida varios códigos caen
    en el mismo medio minuto. Con este reloj cada código es de un paso nuevo.
    """

    def __init__(self) -> None:
        self.momento = datetime.now(UTC)

    def __call__(self) -> datetime:
        return self.momento

    def codigo_nuevo(self, secreto: str) -> str:
        self.momento += timedelta(seconds=30)
        return pyotp.TOTP(secreto).at(self.momento)

    def codigo_actual(self, secreto: str) -> str:
        return pyotp.TOTP(secreto).at(self.momento)


RELOJ = RelojTotp()
seguridad.reloj_totp = RELOJ  # type: ignore[assignment]


class Sesiones:
    def __init__(self, http: TestClient) -> None:
        self.http = http
        self.secretos: dict[str, str] = {}
        self.refresco: dict[str, str] = {}

    def codigo(self, correo: str) -> str:
        return RELOJ.codigo_nuevo(self.secretos[correo])

    def entrar(self, correo: str, clave: str = CLAVE, *, reautenticar: bool = True) -> str:
        r = self.http.post("/auth/entrar", json={"correo": correo, "clave": clave})
        assert r.status_code == 200, r.text
        pre = {"Authorization": f"Bearer {r.json()['token_preautenticacion']}"}
        if r.json()["paso"] == "inscribir_mfa":
            ins = self.http.post("/auth/mfa/inscribir", headers=pre)
            assert ins.status_code == 200, ins.text
            self.secretos[correo] = ins.json()["secreto"]
        v = self.http.post("/auth/mfa/verificar", headers=pre, json={"codigo": self.codigo(correo)})
        assert v.status_code == 200, v.text
        token = v.json()["token_acceso"]
        self.refresco[token] = v.json()["token_refresco"]
        if reautenticar:
            self.reautenticar(correo, token)
        return token

    def reautenticar(self, correo: str, token: str, clave: str = CLAVE) -> None:
        r = self.http.post(
            "/auth/reautenticar",
            headers={"Authorization": f"Bearer {token}"},
            json={"clave": clave, "codigo": self.codigo(correo)},
        )
        assert r.status_code == 204, r.text

    def activar(self, token_activacion: str) -> None:
        r = self.http.post("/auth/activar", json={"token": token_activacion, "clave": CLAVE})
        assert r.status_code == 204, r.text


@pytest.fixture(scope="session")
def sesiones(cliente_http) -> Sesiones:
    return Sesiones(cliente_http)


def cabeceras(token: str, organizacion: str | None = None) -> dict[str, str]:
    h = {"Authorization": f"Bearer {token}"}
    if organizacion:
        h["X-Organizacion"] = organizacion
    return h


@pytest.fixture(scope="session")
def admin_plataforma(sesiones) -> str:
    """No hay cuentas por defecto: la prueba crea la suya como lo haría la instalación."""
    correo = correo_aleatorio("plataforma")
    with transaccion() as db:
        db.execute(
            text(
                "INSERT INTO usuarios (correo, nombre, clave_hash, estado, rol_plataforma)"
                " VALUES (:c, 'Admin Plataforma', :h, 'activo', 'plataforma_admin')"
            ),
            {"c": correo, "h": hashear_clave(CLAVE)},
        )
    return sesiones.entrar(correo)


@pytest.fixture
def nueva_empresa(cliente_http, sesiones, admin_plataforma):
    """Crea una organización con su admin activado y con sesión. Devuelve (org_id, token_admin, correo_admin)."""

    def crear():
        correo = correo_aleatorio("admin")
        r = cliente_http.post(
            "/plataforma/organizaciones",
            headers=cabeceras(admin_plataforma),
            json={
                "razon_social": "Empresa de prueba SAC",
                "ruc": ruc_aleatorio(),
                "admin_correo": correo,
                "admin_nombre": "Admin Empresa",
            },
        )
        assert r.status_code == 201, r.text
        sesiones.activar(r.json()["token_activacion"])
        return r.json()["organizacion_id"], sesiones.entrar(correo), correo

    return crear


@pytest.fixture
def miembro(cliente_http, sesiones):
    """Invita a un miembro con un rol, lo activa y le abre sesión. Devuelve (membresia_id, token)."""

    def invitar(org: str, token_admin: str, rol: str):
        correo = correo_aleatorio(rol)
        r = cliente_http.post(
            "/miembros",
            headers=cabeceras(token_admin, org),
            json={"correo": correo, "nombre": "Miembro Prueba", "rol": rol},
        )
        assert r.status_code == 201, r.text
        sesiones.activar(r.json()["token_activacion"])
        return r.json()["membresia_id"], sesiones.entrar(correo)

    return invitar
