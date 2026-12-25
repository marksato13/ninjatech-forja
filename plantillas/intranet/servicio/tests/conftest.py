"""La API completa contra un directorio simulado que firma de verdad y valida PKCE."""

import importlib.util
import tempfile
import uuid
from dataclasses import dataclass
from os import environ
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import proveedor
import pytest

environ.update(
    INTRANET_ORGANIZACION_ID=str(uuid.uuid4()),
    INTRANET_CARPETA_ARCHIVOS=tempfile.mkdtemp(prefix="intranet-pruebas-"),
    INTRANET_SSO_EMISOR=proveedor.EMISOR,
    INTRANET_SSO_CLIENTE_ID=proveedor.CLIENTE_ID,
    INTRANET_SSO_CLIENTE_SECRETO=proveedor.CLIENTE_SECRETO,
    INTRANET_SSO_URL_DE_VUELTA="http://127.0.0.1:3121/entrar/volver",
    INTRANET_SSO_DOMINIOS="demo.example.com",
)

_ruta = Path(__file__).parents[3] / "nucleo-servicios" / "tests" / "conftest.py"
_spec = importlib.util.spec_from_file_location("conftest_nucleo", _ruta)
nucleo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nucleo)

from fastapi.testclient import TestClient  # noqa: E402
from nucleo.db import EQUIPO, transaccion  # noqa: E402
from nucleo.modelos import Membresia, Organizacion, Usuario  # noqa: E402

from intranet import sso  # noqa: E402
from intranet.app import app  # noqa: E402
from intranet.config import configuracion  # noqa: E402

motor_dueno = nucleo.motor_dueno
sso.abrir_http = lambda: TestClient(proveedor.app, base_url=proveedor.EMISOR, follow_redirects=False)
ORG = configuracion().organizacion_id


@dataclass
class Quien:
    http: TestClient
    clave: str
    token: str = ""
    refresco: str = ""
    id: str = ""

    def pedir(self, metodo: str, ruta: str, **kw):
        return self.http.request(metodo, ruta, headers=nucleo.cabeceras(self.token, str(ORG)), **kw)

    def get(self, ruta: str, **kw):
        return self.pedir("GET", ruta, **kw)

    def post(self, ruta: str, **kw):
        return self.pedir("POST", ruta, **kw)

    def put(self, ruta: str, **kw):
        return self.pedir("PUT", ruta, **kw)


class Directorio:
    """Recorre la entrada como lo haría el navegador."""

    def __init__(self, http: TestClient) -> None:
        self.http = http

    def ir(self, clave: str, *, confirmar: bool = False) -> dict:
        r = self.http.post("/sso/iniciar", json={"confirmar": confirmar})
        assert r.status_code == 200, r.text
        with sso.abrir_http() as idp:
            v = idp.get(r.json()["url"] + f"&persona={clave}")
        assert v.status_code == 303, v.text
        vuelta = {k: x[0] for k, x in parse_qs(urlsplit(v.headers["location"]).query).items()}
        return {"intento": r.json()["intento"], **vuelta}

    def completar(self, clave: str, **kw):
        return self.http.post("/sso/completar", json=self.ir(clave, **kw))

    def entrar(self, clave: str, **kw) -> Quien:
        r = self.completar(clave, **kw)
        assert r.status_code == 200, r.text
        q = Quien(self.http, clave, r.json()["token_acceso"], r.json()["token_refresco"])
        q.id = q.get("/auth/yo").json()["id"]
        return q

    def alta(self, **datos) -> str:
        clave = f"p{uuid.uuid4().hex[:10]}"
        proveedor.PERSONAS[clave] = {
            "email": f"{clave}@demo.example.com",
            "email_verified": True,
            "name": f"Persona {clave}",
        } | datos
        return clave


@pytest.fixture(scope="session")
def http() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def directorio(http) -> Directorio:
    with transaccion(organizacion=ORG, alcance=EQUIPO) as db:
        db.add(Organizacion(id=ORG, razon_social="Empresa de prueba SAC", ruc=nucleo.ruc_aleatorio(), estado="activa"))
        for clave in ("elena", "marco"):
            u = Usuario(correo=f"{clave}@demo.example.com", nombre=clave.title(), estado="activo")
            db.add(u)
            db.flush()
            db.add(Membresia(organization_id=ORG, usuario_id=u.id, rol="admin", estado="activa"))
    return Directorio(http)


@pytest.fixture(scope="session")
def elena(directorio) -> Quien:
    """Administra."""
    return directorio.entrar("elena")


@pytest.fixture(scope="session")
def marco(directorio) -> Quien:
    """También administra."""
    return directorio.entrar("marco")


@pytest.fixture
def persona(directorio, elena):
    def crear(**ficha) -> Quien:
        q = directorio.entrar(directorio.alta())
        if ficha:
            r = elena.put(f"/intranet/personas/{q.id}/ficha", json=ficha)
            assert r.status_code == 200, r.text
        return q

    return crear
