"""Un cliente no ve ni toca lo de otro: por HTTP y en la base."""

import uuid

import pytest
from nucleo.catalogo_tablas import TABLAS_DE_EMPRESA
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

PDF = b"%PDF-1.7 prueba"
TABLAS_DEL_PORTAL = {"solicitudes", "mensajes_solicitud", "documentos", "cobros", "contadores_solicitud"}
POR_CLIENTE = TABLAS_DEL_PORTAL - {"contadores_solicitud"}


@pytest.fixture(scope="module")
def de_beto(e):
    s = e.beto.post("/portal/solicitudes", json={"asunto": "Privado de Beto", "texto": "Hola"})
    d = e.admin.post("/portal/documentos", data={"cliente_id": e.beto.cliente_id}, files={"archivo": ("beto.pdf", PDF)})
    c = e.admin.post(
        "/portal/cobros",
        json={"cliente_id": e.beto.cliente_id, "concepto": "Soporte", "importe": "100.00", "vence_el": "2030-01-31"},
    )
    assert (s.status_code, d.status_code, c.status_code) == (201, 201, 201), (s.text, d.text, c.text)
    return {"solicitud": s.json()["id"], "documento": d.json()["id"], "cobro": c.json()["id"]}


@pytest.mark.parametrize("quien", ["ana", "ajeno"])
def test_lo_de_otro_da_404_y_no_sale_en_listas(e, de_beto, quien):
    q = getattr(e, quien)
    for metodo, ruta, cuerpo in (
        ("GET", f"/portal/solicitudes/{de_beto['solicitud']}", None),
        ("POST", f"/portal/solicitudes/{de_beto['solicitud']}/mensajes", {"texto": "me cuelo"}),
        ("GET", f"/portal/documentos/{de_beto['documento']}/archivo", None),
    ):
        assert q.pedir(metodo, ruta, json=cuerpo).status_code == 404, ruta
    for lista in ("solicitudes?ver=todas", "documentos", "cobros"):
        separador = "&" if "?" in lista else "?"
        for ruta in (f"/portal/{lista}", f"/portal/{lista}{separador}cliente_id={e.beto.cliente_id}"):
            ids = {f["id"] for f in q.get(ruta).json()["filas"]}
            assert not ids & set(de_beto.values()), ruta


def test_beto_si_ve_lo_suyo(e, de_beto):
    assert e.beto.get(f"/portal/solicitudes/{de_beto['solicitud']}").status_code == 200
    assert e.beto.get(f"/portal/documentos/{de_beto['documento']}/archivo").content == PDF
    assert [c["id"] for c in e.beto.get("/portal/cobros").json()["filas"]] == [de_beto["cobro"]]


def test_no_se_crea_a_nombre_de_otro_cliente(e):
    r = e.ana.post("/portal/solicitudes", json={"asunto": "Suplanto", "texto": "x", "cliente_id": e.beto.cliente_id})
    assert r.status_code == 404
    r = e.ajeno.post("/portal/solicitudes", json={"asunto": "Suplanto", "texto": "x", "cliente_id": e.beto.cliente_id})
    assert r.status_code == 404


def test_la_persona_cliente_no_gestiona(e, de_beto):
    cobro, documento = de_beto["cobro"], de_beto["documento"]
    for metodo, ruta, extra in (
        ("POST", "/portal/cobros", {"json": {}}),
        ("POST", f"/portal/cobros/{cobro}/pagado", {"json": {"pagado_el": "2026-01-01"}}),
        ("POST", f"/portal/cobros/{cobro}/anular", {}),
        ("POST", "/portal/documentos", {"files": {"archivo": ("x.pdf", PDF)}}),
        ("POST", f"/portal/documentos/{documento}/retirar", {}),
        ("GET", f"/portal/clientes/{e.beto.cliente_id}/personas", {}),
        ("GET", "/clientes", {}),
        ("GET", "/miembros", {}),
        ("GET", "/auditoria", {}),
    ):
        # 403 o 422: se valida el cuerpo o el permiso, pero nunca pasa.
        assert e.beto.pedir(metodo, ruta, **extra).status_code in (403, 422), ruta


def test_la_base_aisla_sin_filtros_en_el_codigo(e, de_beto, base):
    with base(e.ana) as db:
        for tabla in POR_CLIENTE:
            ajenas = db.scalar(text(f"SELECT count(*) FROM {tabla} WHERE cliente_id <> :c"), {"c": e.ana.cliente_id})  # noqa: S608
            assert ajenas == 0, tabla
    with base(e.admin) as db:
        for tabla in POR_CLIENTE:
            assert db.scalar(text(f"SELECT count(*) FROM {tabla}")) > 0, tabla  # noqa: S608


@pytest.mark.parametrize(
    "sentencia",
    [
        "UPDATE cobros SET estado = 'anulado'",
        "UPDATE documentos SET retirado_en = now()",
    ],
)
def test_la_base_no_deja_que_un_cliente_cambie_cobros_ni_documentos(e, de_beto, base, sentencia):
    with base(e.beto) as db:
        assert db.execute(text(sentencia)).rowcount == 0


def test_la_base_no_deja_firmar_como_el_equipo(e, de_beto, base):
    with pytest.raises(ProgrammingError, match="row-level security"):
        with base(e.beto) as db:
            db.execute(
                text(
                    "INSERT INTO mensajes_solicitud"
                    " (organization_id, cliente_id, solicitud_id, autor_id, del_equipo, texto)"
                    " SELECT organization_id, cliente_id, id, creada_por, true, 'falso' FROM solicitudes LIMIT 1"
                )
            )


def test_toda_tabla_del_portal_tiene_rls_forzado_y_alcance(e, base):
    with base(e.admin) as db:
        filas = db.execute(
            text(
                "SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity,"
                " (SELECT count(*) FROM pg_policies p WHERE p.tablename = c.relname AND p.policyname = 'alcance')"
                " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                " JOIN information_schema.columns i ON i.table_name = c.relname AND i.column_name = 'organization_id'"
                " WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relname <> 'bitacora_seguridad'"
            )
        ).all()
    assert {f[0] for f in filas} == TABLAS_DE_EMPRESA | TABLAS_DEL_PORTAL, "Hay una tabla de empresa sin declarar"
    for tabla, forzado, alcance in filas:
        assert forzado, tabla
        assert (tabla not in POR_CLIENTE) or alcance == 1, tabla


def test_ids_inventados_dan_404(e):
    assert e.admin.get(f"/portal/solicitudes/{uuid.uuid4()}").status_code == 404
    assert e.admin.post(f"/portal/cobros/{uuid.uuid4()}/anular").status_code == 404


def test_toda_ruta_del_portal_pide_permiso_y_confirma_antes_de_responder():
    from portal import cobros, documentos, personas, resumen, solicitudes

    rutas = [r for m in (cobros, documentos, personas, resumen, solicitudes) for r in m.router.routes]
    assert len(rutas) >= 15
    for ruta in rutas:
        guardias = [d for d in ruta.dependant.dependencies if hasattr(d.call, "permiso")]
        assert len(guardias) == 1, ruta.path
        assert guardias[0].scope == "function", f"{ruta.path} responde antes de confirmar"
