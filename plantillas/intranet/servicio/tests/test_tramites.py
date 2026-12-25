"""Trámites: orden, plazos y quién decide."""

from datetime import timedelta

from ayudas import base, ids, pedir_tramite
from nucleo.comun.entrada import hoy
from sqlalchemy import text


def test_recorre_sus_pasos_en_orden(elena, persona):
    jefa = persona()
    q, ajeno = persona(jefe_id=jefa.id), persona()
    tr = pedir_tramite(q)
    ruta = f"/intranet/tramites/{tr['id']}"
    assert [p["aprueba"] for p in tr["pasos"]] == [jefa.get("/auth/yo").json()["nombre"], "Quien administra"]
    assert tr["vence_el"] == str(hoy() + timedelta(days=3))
    assert tr["id"] in ids(jefa, "por_decidir") and tr["id"] not in ids(elena, "por_decidir")
    assert ajeno.get(ruta).status_code == 404
    assert ajeno.post(f"{ruta}/decidir", json={"aprobar": True}).status_code == 404
    assert elena.post(f"{ruta}/decidir", json={"aprobar": True}).status_code == 409  # todavía no le toca
    assert q.post(f"{ruta}/decidir", json={"aprobar": True}).status_code == 409  # es suyo
    r = jefa.post(f"{ruta}/decidir", json={"aprobar": True}).json()
    assert r["estado"] == "en_curso" and r["paso"] == "Registro" and r["puede_decidir"] is False
    assert jefa.get(ruta).status_code == 200  # sigue viendo lo que aprobó
    r = elena.post(f"{ruta}/decidir", json={"aprobar": True, "comentario": "Registrado"}).json()
    assert r["estado"] == "aprobado" and r["pasos"][1]["comentario"] == "Registrado"
    assert elena.post(f"{ruta}/decidir", json={"aprobar": True}).status_code == 409


def test_rechazar_cierra_y_pide_motivo(persona):
    jefa = persona()
    q = persona(jefe_id=jefa.id)
    ruta = f"/intranet/tramites/{pedir_tramite(q)['id']}"
    assert jefa.post(f"{ruta}/decidir", json={"aprobar": False}).status_code == 422
    r = jefa.post(f"{ruta}/decidir", json={"aprobar": False, "comentario": "Hay cierre de mes"}).json()
    assert r["estado"] == "rechazado" and r["pasos"][1]["decision"] is None
    assert q.post(f"{ruta}/cancelar").status_code == 409


def test_si_nadie_responde_lo_resuelve_quien_administra(elena, persona):
    jefa = persona()
    tr = pedir_tramite(persona(jefe_id=jefa.id))
    with base() as db:
        db.execute(
            text("UPDATE pasos_tramite SET vence_el = :v WHERE tramite_id = :t AND orden = 1"),
            {"v": hoy() - timedelta(days=1), "t": tr["id"]},
        )
    assert tr["id"] in ids(elena, "por_decidir")
    assert elena.get(f"/intranet/tramites/{tr['id']}").json()["vencido"] is True
    r = elena.post(f"/intranet/tramites/{tr['id']}/decidir", json={"aprobar": True}).json()
    assert r["pasos"][0]["decidido_por"] == "Elena"


def test_por_area_y_sin_candidatos(elena, persona):
    q = persona()  # sin jefe: el primer paso pasa a quien administra
    antes = pedir_tramite(q, "compra")
    assert antes["pasos"][0]["aprueba"] == "Quien administra"
    contadora = persona(area="Administración")
    tr = pedir_tramite(q, "compra")
    assert tr["pasos"][1]["aprueba"] == "Área de Administración"
    elena.post(f"/intranet/tramites/{tr['id']}/decidir", json={"aprobar": True})
    assert tr["id"] in ids(contadora, "por_decidir")
    r = contadora.post(f"/intranet/tramites/{tr['id']}/decidir", json={"aprobar": True})
    assert r.json()["estado"] == "aprobado"
    # De su propia área: no puede aprobarse a sí misma aunque el paso sea del área.
    propio = pedir_tramite(contadora, "compra")
    assert propio["puede_decidir"] is False


def test_cancelar_es_solo_de_quien_pidio(elena, persona):
    q = persona()
    ruta = f"/intranet/tramites/{pedir_tramite(q)['id']}"
    assert elena.post(f"{ruta}/cancelar").status_code == 409
    assert q.post(f"{ruta}/cancelar").json()["estado"] == "cancelado"
    r = q.post("/intranet/tramites", json={"flujo": "inventado", "asunto": "abc", "detalle": "x"})
    assert r.status_code == 422
