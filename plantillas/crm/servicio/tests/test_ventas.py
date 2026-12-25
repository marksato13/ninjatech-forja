"""El embudo: crear, mover, repartir y cerrar oportunidades, y las tareas que nacen de ello."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal

import pytest
from nucleo.comun.entrada import hoy
from sqlalchemy import text


def tareas(quien, op):
    return quien.get(f"/crm/tareas?ver=todas&oportunidad_id={op['id']}").json()["filas"]


def mover(quien, op, hasta, desde=None):
    return quien.post(f"/crm/oportunidades/{op['id']}/mover", json={"desde": desde or op["etapa"], "hasta": hasta})


def test_nace_con_responsable_y_su_primera_tarea(e, venta):
    op = venta(importe="1250.50", cierre_previsto=str(hoy()))
    assert (op["etapa"], op["estado"], op["responsable"], op["importe"]) == ("nuevo", "abierta", "Vera", "1250.50")
    assert op["proxima"] == {
        "titulo": "Hacer el primer contacto",
        "vence_el": str(hoy() + timedelta(days=1)),
        "vencida": False,
    }
    assert op["actividades"][0]["autor"] == "Vera"


def test_mover_cambia_la_tarea_del_embudo_y_respeta_las_escritas_a_mano(e, venta):
    op = venta()
    propia = {"contacto_id": op["contacto_id"], "oportunidad_id": op["id"], "vence_el": str(hoy())}
    assert e.vera.post("/crm/tareas", json={**propia, "titulo": "Llevar muestra"}).status_code == 201
    r = mover(e.tito, op, "propuesta")
    assert (r.status_code, r.json()["etapa"], r.json()["dias_en_etapa"]) == (200, "propuesta", 0)
    assert [t["titulo"] for t in tareas(e.vera, op)] == ["Llevar muestra", "Preguntar por la propuesta"]
    assert r.json()["actividades"][0]["texto"] == "De «Nuevo» a «Propuesta enviada»"


def test_dos_personas_no_se_pisan_al_mover(e, venta):
    op = venta()
    with ThreadPoolExecutor(2) as hilos:
        a = hilos.submit(mover, e.vera, op, "contactado")
        b = hilos.submit(mover, e.tito, op, "negociacion")
    assert sorted([a.result().status_code, b.result().status_code]) == [200, 409]
    assert len(tareas(e.vera, op)) == 1
    assert mover(e.vera, op, "inventada").status_code == 422


def test_cerrar_exige_motivo_si_se_pierde_y_reabrir_la_devuelve(e, venta):
    op = venta()
    ruta = f"/crm/oportunidades/{op['id']}"
    assert e.vera.post(f"{ruta}/cerrar", json={"resultado": "perdida"}).status_code == 422
    assert e.vera.post(f"{ruta}/reabrir").status_code == 409
    r = e.vera.post(f"{ruta}/cerrar", json={"resultado": "perdida", "motivo": "El precio"}).json()
    assert (r["estado"], r["motivo_perdida"], r["proxima"]) == ("perdida", "El precio", None)
    assert mover(e.vera, op, "propuesta").status_code == 409
    assert e.vera.put(ruta, json={"titulo": "Otro nombre"}).status_code == 409
    r = e.vera.post(f"{ruta}/reabrir").json()
    assert (r["estado"], r["motivo_perdida"], r["proxima"]["titulo"]) == ("abierta", None, "Hacer el primer contacto")
    assert (
        e.vera.post(f"{ruta}/cerrar", json={"resultado": "ganada", "motivo": "sobra"}).json()["motivo_perdida"] is None
    )


def test_repartir_es_de_quien_administra_y_lo_libre_lo_toma_cualquiera(e, venta):
    op = venta()
    ruta = f"/crm/oportunidades/{op['id']}/responsable"
    assert e.tito.post(ruta, json={"responsable_id": e.tito.id}).status_code == 403
    assert e.admin.post(ruta, json={"responsable_id": e.ajeno.id}).status_code == 409
    assert e.admin.post(ruta, json={"responsable_id": None}).json()["responsable"] is None
    assert e.tito.post(ruta, json={"responsable_id": e.vera.id}).status_code == 403
    r = e.tito.post(ruta, json={"responsable_id": e.tito.id})
    assert (r.status_code, r.json()["responsable"]) == (200, "Tito")
    assert tareas(e.tito, op)[0]["responsable"] == "Tito"


def test_tablero_suma_por_moneda_y_filtra(e, venta):
    antes = {c["etapa"]: c for c in e.tito.get("/crm/tablero?ver=mias").json()}["negociacion"]
    assert antes["cuantas"] == 0
    for importe, moneda in (("0.10", "PEN"), ("0.20", "PEN"), ("99.99", "USD"), (None, "PEN")):
        mover(e.tito, venta(e.tito, importe=importe, moneda=moneda), "negociacion")
    c = {c["etapa"]: c for c in e.tito.get("/crm/tablero?ver=mias").json()}["negociacion"]
    assert c["cuantas"] == len(c["filas"]) == 4
    assert {x["moneda"]: Decimal(x["importe"]) for x in c["totales"]} == {
        "PEN": Decimal("0.30"),
        "USD": Decimal("99.99"),
    }
    assert {f["responsable"] for c in e.vera.get("/crm/tablero?ver=mias").json() for f in c["filas"]} <= {"Vera"}


@pytest.mark.parametrize("importe", ["0", "-5", "1.234", "NaN", "99999999999"])
def test_importes_imposibles(e, contacto, importe):
    r = e.vera.post("/crm/oportunidades", json={"contacto_id": contacto()["id"], "titulo": "Mala", "importe": importe})
    assert r.status_code == 422


def test_se_marca_detenida_al_pasar_los_dias_de_su_etapa(e, venta, base):
    op = venta()
    antes = e.vera.get("/crm/resumen").json()["detenidas"]
    with base(e.vera) as db:
        db.execute(
            text("UPDATE oportunidades SET etapa_desde = now() - interval '3 days' WHERE id = :i"), {"i": op["id"]}
        )
    r = e.vera.get(f"/crm/oportunidades/{op['id']}").json()
    assert (r["dias_en_etapa"], r["detenida"]) == (3, True)
    assert e.vera.get("/crm/resumen").json()["detenidas"] == antes + 1


def test_tarea_hecha_queda_en_la_historia_y_no_se_repite(e, venta):
    op = venta()
    tarea = tareas(e.vera, op)[0]
    for _ in range(2):
        assert e.vera.post(f"/crm/tareas/{tarea['id']}/hecha").status_code == 204
    textos = [a["texto"] for a in e.vera.get(f"/crm/oportunidades/{op['id']}").json()["actividades"]]
    assert textos.count("Tarea hecha: Hacer el primer contacto") == 1
    ayer = {"contacto_id": op["contacto_id"], "titulo": "Tarde", "vence_el": str(hoy() - timedelta(days=1))}
    assert e.vera.post("/crm/tareas", json=ayer).status_code == 422


def test_si_se_va_quien_la_lleva_queda_por_repartir(e, venta, sesiones):
    from conftest import nucleo

    correo = nucleo.correo_aleatorio("temporal")
    m = e.admin.post("/miembros", json={"correo": correo, "nombre": "Temporal", "rol": "usuario"}).json()
    op = venta()
    libres = e.admin.get("/crm/resumen").json()["sin_responsable"]
    ruta = f"/crm/oportunidades/{op['id']}/responsable"
    assert e.admin.post(ruta, json={"responsable_id": m["usuario_id"]}).json()["responsable"] == "Temporal"
    assert e.admin.post(f"/miembros/{m['membresia_id']}/desactivar").status_code == 200
    assert e.vera.get(f"/crm/oportunidades/{op['id']}").json()["responsable"] is None
    assert e.admin.get("/crm/resumen").json()["sin_responsable"] == libres + 1
    assert e.tito.post(ruta, json={"responsable_id": e.tito.id}).status_code == 200
