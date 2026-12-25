"""Reusa las piezas de prueba del núcleo y las apunta a la API del portal."""

import importlib.util
import tempfile
import uuid
from dataclasses import dataclass
from os import environ
from pathlib import Path

import pytest

environ.setdefault("PORTAL_CARPETA_ARCHIVOS", tempfile.mkdtemp(prefix="portal-pruebas-"))

_ruta = Path(__file__).parents[3] / "nucleo-servicios" / "tests" / "conftest.py"
_spec = importlib.util.spec_from_file_location("conftest_nucleo", _ruta)
nucleo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nucleo)

from fastapi.testclient import TestClient  # noqa: E402

from portal.app import app  # noqa: E402

admin_plataforma = nucleo.admin_plataforma
motor_dueno = nucleo.motor_dueno
sesiones = nucleo.sesiones


@pytest.fixture(scope="session")
def cliente_http() -> TestClient:
    return TestClient(app)


@dataclass
class Quien:
    """Una persona con su sesión y su empresa puestas."""

    http: TestClient
    org: str
    token: str
    cliente_id: str | None = None

    def pedir(self, metodo: str, ruta: str, **kw):
        return self.http.request(metodo, ruta, headers=nucleo.cabeceras(self.token, self.org), **kw)

    def get(self, ruta: str, **kw):
        return self.pedir("GET", ruta, **kw)

    def post(self, ruta: str, **kw):
        return self.pedir("POST", ruta, **kw)


@dataclass
class Escenario:
    admin: Quien
    usuario: Quien
    ana: Quien  # persona del cliente A
    beto: Quien  # persona del cliente B
    ajeno: Quien  # administra otra empresa


@pytest.fixture(scope="session")
def e(cliente_http, sesiones, admin_plataforma) -> Escenario:
    def empresa() -> Quien:
        correo = nucleo.correo_aleatorio("admin")
        r = cliente_http.post(
            "/plataforma/organizaciones",
            headers=nucleo.cabeceras(admin_plataforma),
            json={
                "razon_social": "Empresa de prueba SAC",
                "ruc": nucleo.ruc_aleatorio(),
                "admin_correo": correo,
                "admin_nombre": "Admin Empresa",
            },
        )
        assert r.status_code == 201, r.text
        sesiones.activar(r.json()["token_activacion"])
        return Quien(cliente_http, r.json()["organizacion_id"], sesiones.entrar(correo))

    admin, ajeno = empresa(), empresa()

    def persona(nombre: str) -> Quien:
        c = admin.post("/clientes", json={"ruc": nucleo.ruc_aleatorio(), "razon_social": f"Cliente de {nombre}"})
        correo = nucleo.correo_aleatorio(nombre.lower())
        r = admin.post(f"/portal/clientes/{c.json()['id']}/personas", json={"correo": correo, "nombre": nombre})
        assert r.status_code == 201, r.text
        sesiones.activar(r.json()["token_activacion"])
        return Quien(cliente_http, admin.org, sesiones.entrar(correo, reautenticar=False), c.json()["id"])

    correo = nucleo.correo_aleatorio("usuario")
    r = admin.post("/miembros", json={"correo": correo, "nombre": "Del equipo", "rol": "usuario"})
    sesiones.activar(r.json()["token_activacion"])
    usuario = Quien(cliente_http, admin.org, sesiones.entrar(correo))
    return Escenario(admin, usuario, persona("Ana"), persona("Beto"), ajeno)


@pytest.fixture
def base(e):
    """La base con el alcance de una persona, sin pasar por el código de las rutas."""
    from nucleo.db import transaccion

    def abrir(quien: Quien, alcance: str | None = None):
        return transaccion(
            organizacion=uuid.UUID(quien.org), usuario=uuid.uuid4(), alcance=alcance or quien.cliente_id or "equipo"
        )

    return abrir
