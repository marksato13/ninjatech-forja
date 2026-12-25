"""Reusa las piezas de prueba del núcleo y las apunta a la API del CRM."""

import importlib.util
import tempfile
import uuid
from dataclasses import dataclass
from os import environ
from pathlib import Path

import pytest

environ["CRM_CARPETA_CORREOS"] = tempfile.mkdtemp(prefix="crm-pruebas-")
environ["CRM_REMITENTE"] = "ventas@example.com"
environ["CRM_URL_WEB"] = "https://crm.example.com"

_ruta = Path(__file__).parents[3] / "nucleo-servicios" / "tests" / "conftest.py"
_spec = importlib.util.spec_from_file_location("conftest_nucleo", _ruta)
nucleo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nucleo)

from fastapi.testclient import TestClient  # noqa: E402

from crm.app import app  # noqa: E402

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
    id: str = ""
    correo: str = ""

    def pedir(self, metodo: str, ruta: str, **kw):
        return self.http.request(metodo, ruta, headers=nucleo.cabeceras(self.token, self.org), **kw)

    def get(self, ruta: str, **kw):
        return self.pedir("GET", ruta, **kw)

    def post(self, ruta: str, **kw):
        return self.pedir("POST", ruta, **kw)

    def put(self, ruta: str, **kw):
        return self.pedir("PUT", ruta, **kw)


@dataclass
class Escenario:
    admin: Quien
    vera: Quien  # vende
    tito: Quien  # vende
    ajeno: Quien  # administra otra empresa


@pytest.fixture(scope="module")
def e(cliente_http, sesiones, admin_plataforma) -> Escenario:
    """Una empresa nueva por archivo: así los totales y las listas son exactos."""

    def abrir(correo: str, org: str) -> Quien:
        token = sesiones.entrar(correo)
        yo = cliente_http.get("/auth/yo", headers=nucleo.cabeceras(token)).json()
        return Quien(cliente_http, org, token, yo["id"], correo)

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
        return abrir(correo, r.json()["organizacion_id"])

    admin, ajeno = empresa(), empresa()

    def vende(nombre: str) -> Quien:
        correo = nucleo.correo_aleatorio(nombre.lower())
        r = admin.post("/miembros", json={"correo": correo, "nombre": nombre, "rol": "usuario"})
        assert r.status_code == 201, r.text
        sesiones.activar(r.json()["token_activacion"])
        return abrir(correo, admin.org)

    return Escenario(admin, vende("Vera"), vende("Tito"), ajeno)


@pytest.fixture
def base():
    """La base con la empresa de una persona, sin pasar por el código de las rutas."""
    from nucleo.db import transaccion

    def abrir(quien: Quien, alcance: str = "equipo"):
        return transaccion(organizacion=uuid.UUID(quien.org), usuario=uuid.uuid4(), alcance=alcance)

    return abrir


@pytest.fixture
def contacto(e):
    def crear(quien: Quien | None = None, **datos) -> dict:
        datos = {"nombre": "Carla", "correo": nucleo.correo_aleatorio("carla"), **datos}
        r = (quien or e.vera).post("/crm/contactos", json=datos)
        assert r.status_code == 201, r.text
        return r.json()

    return crear


@pytest.fixture
def venta(e, contacto):
    def crear(quien: Quien | None = None, **datos) -> dict:
        quien = quien or e.vera
        datos = {"contacto_id": contacto(quien)["id"], "titulo": "Venta de prueba", **datos}
        r = quien.post("/crm/oportunidades", json=datos)
        assert r.status_code == 201, r.text
        return r.json()

    return crear


@pytest.fixture
def fuente(e):
    """Una entrada de interesados abierta. Devuelve cómo llamarla."""
    r = e.admin.post("/crm/fuentes", json={"nombre": "Formulario"})
    assert r.status_code == 201, r.text

    def llegar(token: str = r.json()["token"], **datos):
        return e.admin.http.post("/captacion", headers={"Authorization": f"Bearer {token}"}, json=datos)

    llegar.id = r.json()["id"]
    llegar.token = r.json()["token"]
    return llegar
