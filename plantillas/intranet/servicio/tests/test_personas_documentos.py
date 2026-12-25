"""Directorio y documentos con versiones."""

from uuid import uuid4

import pytest
from ayudas import PDF, base, subir
from sqlalchemy import text


def test_la_ficha_la_cambia_quien_administra(elena, persona):
    q = persona()
    ruta = f"/intranet/personas/{q.id}/ficha"
    assert q.put(ruta, json={"cargo": "Gerente"}).status_code == 403
    r = elena.put(ruta, json={"area": "Ventas", "cargo": "Asesor", "telefono": "Anexo 104", "jefe_id": elena.id})
    assert r.json()["jefe"] == "Elena"
    assert q.get(f"/intranet/personas/{q.id}").json()["area"] == "Ventas"


def test_la_cadena_de_mando_no_da_la_vuelta(elena, persona):
    a = persona()
    b = persona(jefe_id=a.id)
    c = persona(jefe_id=b.id)
    for jefe in (a.id, b.id, c.id):
        assert elena.put(f"/intranet/personas/{a.id}/ficha", json={"jefe_id": jefe}).status_code == 409
    assert elena.put(f"/intranet/personas/{a.id}/ficha", json={"jefe_id": str(uuid4())}).status_code == 409


def test_quien_salio_solo_lo_ve_quien_administra(elena, persona):
    q, otra = persona(), persona()
    m = elena.get(f"/intranet/personas/{q.id}").json()["membresia_id"]
    elena.post(f"/miembros/{m}/desactivar")
    assert otra.get(f"/intranet/personas/{q.id}").status_code == 404
    assert elena.get(f"/intranet/personas/{q.id}").json()["con_acceso"] is False


def test_una_version_rige_cuando_otra_persona_la_aprueba(elena, marco, persona):
    autora, lector = persona(), persona()
    d = subir(autora).json()
    ruta = f"/intranet/documentos/{d['id']}"
    assert d["vigente"] is None and d["pendiente"] == 1
    assert lector.get(ruta).status_code == 404
    assert lector.get(f"{ruta}/versiones/1/archivo").status_code == 404
    assert autora.post(f"{ruta}/versiones/1/resolver", json={"aprobar": True}).status_code == 403
    r = elena.post(f"{ruta}/versiones/1/resolver", json={"aprobar": True}).json()
    assert r["vigente"] == 1 and r["versiones"][0]["resuelta_por"] == "Elena"
    assert lector.get(f"{ruta}/versiones/1/archivo").content == PDF

    assert subir(autora, f"{ruta}/versiones", contenido=PDF + b" 2").status_code == 201
    assert subir(autora, f"{ruta}/versiones").status_code == 409  # ya hay una esperando
    assert lector.get(ruta).json()["vigente"] == 1 and lector.get(ruta).json()["pendiente"] is None
    assert lector.get(f"{ruta}/versiones/2/archivo").status_code == 404
    marco.post(f"{ruta}/versiones/2/resolver", json={"aprobar": True})
    assert [v["estado"] for v in elena.get(ruta).json()["versiones"]] == ["vigente", "reemplazada"]
    # Quien no aprueba ni la subió ve la que rige, no las anteriores.
    assert [v["numero"] for v in lector.get(ruta).json()["versiones"]] == [2]
    assert lector.get(f"{ruta}/versiones/1/archivo").status_code == 404


def test_nadie_aprueba_lo_suyo_ni_rechaza_sin_motivo(elena, marco):
    d = subir(elena).json()
    ruta = f"/intranet/documentos/{d['id']}/versiones/1/resolver"
    assert d["versiones"][0]["puede_resolver"] is False
    assert elena.post(ruta, json={"aprobar": True}).status_code == 409
    assert marco.post(ruta, json={"aprobar": False}).status_code == 422
    r = marco.post(ruta, json={"aprobar": False, "motivo": "Falta la firma"}).json()
    assert r["vigente"] is None and r["versiones"][0]["motivo"] == "Falta la firma"
    assert marco.post(ruta, json={"aprobar": True}).status_code == 409


def test_la_base_tambien_impide_aprobar_lo_propio(elena):
    d = subir(elena).json()
    with pytest.raises(Exception, match="check"), base() as db:
        db.execute(
            text("UPDATE versiones_documento SET estado='vigente', resuelta_por=subida_por WHERE documento_id=:d"),
            {"d": d["id"]},
        )


def test_archivo_falso_y_documento_retirado(elena, marco):
    assert subir(elena, contenido=b"<script>").status_code == 415
    assert subir(elena, nombre="x.exe").status_code == 415
    d = subir(elena).json()
    ruta = f"/intranet/documentos/{d['id']}"
    marco.post(f"{ruta}/versiones/1/resolver", json={"aprobar": True})
    assert marco.post(f"{ruta}/retirar").status_code == 204
    assert elena.get(ruta).status_code == 404
    assert elena.get(f"{ruta}/versiones/1/archivo").status_code == 404
