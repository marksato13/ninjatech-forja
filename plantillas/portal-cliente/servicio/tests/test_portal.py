"""Recorridos del portal: conversación, documentos, cobros, personas y resumen."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal

import pytest
from conftest import nucleo

from portal.comun import hoy


def test_conversacion_y_estados(e):
    s = e.ana.post("/portal/solicitudes", json={"asunto": "  No imprime  ", "texto": "Desde ayer"}).json()
    assert (s["asunto"], s["estado"], len(s["mensajes"])) == ("No imprime", "recibida", 1)
    ruta = f"/portal/solicitudes/{s['id']}/mensajes"

    # El cliente no elige el estado: se ignora.
    assert e.ana.post(ruta, json={"texto": "¿Novedades?", "estado": "resuelta"}).json()["estado"] == "recibida"
    assert e.usuario.post(ruta, json={"texto": "Lo vemos"}).json()["estado"] == "en_curso"
    assert e.usuario.post(ruta, json={"texto": "Listo", "estado": "resuelta"}).json()["estado"] == "resuelta"
    final = e.ana.post(ruta, json={"texto": "Volvió a fallar"}).json()
    assert final["estado"] == "en_curso", "contestar una resuelta la reabre"
    assert [m["del_equipo"] for m in final["mensajes"]] == [False, False, True, True, False]
    assert final["mensajes"][2]["autor"] == "Del equipo"


def test_los_numeros_no_se_repiten_aunque_lleguen_a_la_vez(e):
    def crear(i: int) -> int:
        q = e.ana if i % 2 else e.beto
        r = q.post("/portal/solicitudes", json={"asunto": f"Paralela {i}", "texto": "x"})
        assert r.status_code == 201, r.text
        return r.json()["numero"]

    with ThreadPoolExecutor(6) as grupo:
        numeros = list(grupo.map(crear, range(12)))
    assert len(set(numeros)) == 12


def test_los_cuerpos_se_validan(e):
    for cuerpo in ({"asunto": "   ", "texto": "x"}, {"asunto": "Vale", "texto": "x", "estado": "resuelta"}):
        assert e.ana.post("/portal/solicitudes", json=cuerpo).status_code == 422
    assert e.admin.post("/portal/solicitudes", json={"asunto": "Sin cliente", "texto": "x"}).status_code == 422


@pytest.mark.parametrize(
    ("nombre", "contenido", "esperado"),
    [
        ("virus.exe", b"MZ", 415),
        ("pagina.html", b"<script>", 415),
        ("disfrazado.pdf", b"<script>alert(1)</script>", 415),
        (".pdf", b"%PDF-1.7", 415),
        ("grande.pdf", b"%PDF-" + b"0" * (10 * 1024 * 1024), 413),
    ],
)
def test_documentos_que_no_entran(e, nombre, contenido, esperado):
    r = e.admin.post(
        "/portal/documentos", data={"cliente_id": e.ana.cliente_id}, files={"archivo": (nombre, contenido)}
    )
    assert r.status_code == esperado, r.text


def test_un_documento_se_descarga_y_se_retira(e):
    r = e.admin.post(
        "/portal/documentos",
        data={"cliente_id": e.ana.cliente_id},
        files={"archivo": ("../../informe año.pdf", b"%PDF-1.7 informe")},
    )
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["nombre"] == "informe año.pdf"
    ruta = f"/portal/documentos/{d['id']}"
    bajada = e.ana.get(f"{ruta}/archivo")
    assert bajada.content == b"%PDF-1.7 informe"
    assert bajada.headers["content-disposition"].startswith("attachment")
    assert bajada.headers["x-content-type-options"] == "nosniff"
    assert "no-store" in bajada.headers["cache-control"]

    assert e.admin.post(f"{ruta}/retirar").status_code == 204
    assert e.ana.get(f"{ruta}/archivo").status_code == 404
    acciones = {a["accion"] for a in e.admin.get("/auditoria").json()}
    assert {"documento.subir", "documento.descargar", "documento.retirar"} <= acciones


def _cobro(e, importe: str, dias: int, **extra) -> dict:
    cuerpo = {
        "cliente_id": e.ana.cliente_id,
        "concepto": "Mantenimiento",
        "importe": importe,
        "vence_el": str(hoy() + timedelta(days=dias)),
        **extra,
    }
    r = e.admin.post("/portal/cobros", json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()


def test_cobros_vencidos_pagados_y_resumen_exacto(e):
    vencido, vence_hoy, por_vencer = _cobro(e, "0.10", -1), _cobro(e, "0.10", 0), _cobro(e, "0.20", 5)
    dolares = _cobro(e, "50.00", 5, moneda="USD")
    assert (vencido["estado"], vence_hoy["estado"]) == ("vencido", "pendiente")

    resumen = e.ana.get("/portal/resumen").json()
    assert resumen["vista"] == "cliente"
    montos = {p["moneda"]: (Decimal(p["total"]), Decimal(p["vencido"])) for p in resumen["por_pagar"]}
    assert montos == {"PEN": (Decimal("0.40"), Decimal("0.10")), "USD": (Decimal("50.00"), Decimal("0"))}

    pagado = f"/portal/cobros/{vencido['id']}/pagado"
    assert e.admin.post(pagado, json={"pagado_el": str(hoy() + timedelta(days=1))}).status_code == 422
    r = e.admin.post(pagado, json={"pagado_el": str(hoy()), "referencia": "OP 123"})
    assert (r.json()["estado"], r.json()["referencia"]) == ("pagado", "OP 123")
    assert e.admin.post(pagado, json={"pagado_el": str(hoy())}).status_code == 409
    assert e.admin.post(f"/portal/cobros/{dolares['id']}/anular").json()["estado"] == "anulado"

    ids = [c["id"] for c in e.ana.get("/portal/cobros").json()["filas"]]
    assert ids[:2] == [vence_hoy["id"], por_vencer["id"]], "lo pendiente va primero y por vencimiento"


def test_importes_imposibles(e):
    for importe in ("0", "-5", "1.234", "NaN"):
        r = e.admin.post(
            "/portal/cobros",
            json={"cliente_id": e.ana.cliente_id, "concepto": "Malo", "importe": importe, "vence_el": "2030-01-01"},
        )
        assert r.status_code == 422, importe


def test_invitar_pide_ser_admin_y_no_duplica(e):
    ruta = f"/portal/clientes/{e.ana.cliente_id}/personas"
    nueva = {"correo": nucleo.correo_aleatorio("carla"), "nombre": "Carla"}
    assert e.usuario.post(ruta, json=nueva).status_code == 403
    assert e.ajeno.post(ruta, json=nueva).status_code == 404
    r = e.admin.post(ruta, json=nueva)
    assert (r.status_code, r.json()["estado"]) == (201, "invitada")
    assert e.admin.post(ruta, json=nueva).status_code == 409
    assert {p["nombre"]: p["estado"] for p in e.admin.get(ruta).json()} == {"Ana": "activa", "Carla": "invitada"}


def test_desactivar_a_una_persona_le_corta_el_acceso(e, sesiones, cliente_http):
    ruta = f"/portal/clientes/{e.beto.cliente_id}/personas"
    correo = nucleo.correo_aleatorio("dario")
    p = e.admin.post(ruta, json={"correo": correo, "nombre": "Dario"}).json()
    sesiones.activar(p["token_activacion"])
    cabeceras = nucleo.cabeceras(sesiones.entrar(correo, reautenticar=False), e.admin.org)
    assert cliente_http.get("/portal/resumen", headers=cabeceras).status_code == 200
    assert e.admin.post(f"/miembros/{p['membresia_id']}/desactivar").status_code == 200
    assert cliente_http.get("/portal/resumen", headers=cabeceras).status_code == 404


def test_resumen_del_equipo(e):
    r = e.usuario.get("/portal/resumen").json()
    assert (r["vista"], r["cliente"]) == ("equipo", None)
    assert "cobro:gestionar" in r["permisos"] and "persona:gestionar" not in r["permisos"]
