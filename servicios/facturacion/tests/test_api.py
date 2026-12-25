import pytest
from conftest import ORG, ORG_OTRA
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from facturacion.api import crear_router
from facturacion.nucleo import ContextoFacturacion, contexto_facturacion

CUERPO = {
    "tipo": "01",
    "serie": "F001",
    "adquirente": {"tipo_documento": "6", "numero_documento": "20000000002", "nombre": "CLIENTE S.R.L."},
    "lineas": [{"descripcion": "Soporte", "cantidad": "1", "valor_unitario": "100.00"}],
}


@pytest.fixture
def app(servicio):
    app = FastAPI()
    app.include_router(crear_router(servicio))
    return app


def _enlazar(app, motor, emisor, org):
    def ctx():
        with Session(motor) as s:
            yield ContextoFacturacion(org, s, emisor)

    app.dependency_overrides[contexto_facturacion] = ctx


def test_sin_enlazar_al_nucleo_responde_501(app):
    r = TestClient(app).post("/facturacion/comprobantes", json=CUERPO)
    assert r.status_code == 501


def test_emitir_y_consultar(app, motor, emisor):
    _enlazar(app, motor, emisor, ORG)
    cliente = TestClient(app)
    r = cliente.post("/facturacion/comprobantes", json=CUERPO)
    assert r.status_code == 201, r.text
    datos = r.json()
    assert datos["numero"] == "F001-1"
    assert datos["estado"] == "aceptado"
    assert datos["importe_total"] == "118.00"
    r2 = cliente.post("/facturacion/comprobantes", json=CUERPO)
    assert r2.json()["numero"] == "F001-2"
    assert cliente.get(f"/facturacion/comprobantes/{datos['id']}").status_code == 200


def test_otra_empresa_recibe_404(app, motor, emisor):
    _enlazar(app, motor, emisor, ORG)
    cid = TestClient(app).post("/facturacion/comprobantes", json=CUERPO).json()["id"]
    _enlazar(app, motor, emisor, ORG_OTRA)
    assert TestClient(app).get(f"/facturacion/comprobantes/{cid}").status_code == 404


def test_montos_como_numero_json_se_rechazan(app, motor, emisor):
    _enlazar(app, motor, emisor, ORG)
    cuerpo = {**CUERPO, "lineas": [{"descripcion": "x", "cantidad": 1, "valor_unitario": 100.1}]}
    assert TestClient(app).post("/facturacion/comprobantes", json=cuerpo).status_code == 422


def test_regla_de_negocio_da_422(app, motor, emisor):
    _enlazar(app, motor, emisor, ORG)
    cuerpo = {**CUERPO, "serie": "B001"}
    assert TestClient(app).post("/facturacion/comprobantes", json=cuerpo).status_code == 422
