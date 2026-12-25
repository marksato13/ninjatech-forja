"""Una empresa no ve ni toca lo de otra: por HTTP y en la base."""

import uuid

import pytest
from nucleo.catalogo_tablas import TABLAS_DE_EMPRESA
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

TABLAS = {"fuentes", "contactos", "oportunidades", "tareas", "envios", "actividades"}


@pytest.fixture(scope="module")
def de_vera(e):
    c = e.vera.post("/crm/contactos", json={"nombre": "Secreta", "correo": "secreta@example.com"}).json()
    op = e.vera.post("/crm/oportunidades", json={"contacto_id": c["id"], "titulo": "Secreta"}).json()
    e.vera.post(f"/crm/contactos/{c['id']}/correos", json={"asunto": "Secreto", "texto": "Secreto"})
    e.admin.post("/crm/fuentes", json={"nombre": "Secreta"})
    tarea = e.vera.get("/crm/tareas").json()["filas"][0]
    return {"contacto": c["id"], "op": op["id"], "tarea": tarea["id"]}


def test_otra_empresa_recibe_404_en_todo(e, de_vera):
    c, op, tarea = de_vera["contacto"], de_vera["op"], de_vera["tarea"]
    for metodo, ruta, cuerpo in (
        ("GET", f"/crm/contactos/{c}", None),
        ("PUT", f"/crm/contactos/{c}", {"nombre": "Mía", "correo": "x@example.com"}),
        ("POST", f"/crm/contactos/{c}/actividades", {"tipo": "nota", "texto": "x"}),
        ("POST", f"/crm/contactos/{c}/correos", {"asunto": "Hola", "texto": "x"}),
        ("POST", f"/crm/contactos/{c}/preferencia", {"no_escribir": True}),
        ("POST", "/crm/oportunidades", {"contacto_id": c, "titulo": "Me cuelo"}),
        ("POST", "/crm/tareas", {"contacto_id": c, "titulo": "Me cuelo", "vence_el": "2099-01-01"}),
        ("GET", f"/crm/oportunidades/{op}", None),
        ("PUT", f"/crm/oportunidades/{op}", {"titulo": "Mía"}),
        ("POST", f"/crm/oportunidades/{op}/mover", {"desde": "nuevo", "hasta": "propuesta"}),
        ("POST", f"/crm/oportunidades/{op}/cerrar", {"resultado": "ganada"}),
        ("POST", f"/crm/oportunidades/{op}/responsable", {"responsable_id": None}),
        ("POST", f"/crm/tareas/{tarea}/hecha", None),
    ):
        assert e.ajeno.pedir(metodo, ruta, json=cuerpo).status_code == 404, (metodo, ruta)
    listas = ("contactos?q=secret", "oportunidades", "tareas?ver=todas", "envios", "fuentes", "tablero?ver=todas")
    for lista in listas:
        assert "Secret" not in e.ajeno.get(f"/crm/{lista}").text, lista


def test_no_se_mezcla_un_contacto_con_la_venta_de_otro(e, de_vera):
    otro = e.vera.post("/crm/contactos", json={"nombre": "Otro", "correo": "otro@example.com"}).json()
    cuerpo = {"tipo": "nota", "texto": "x", "oportunidad_id": de_vera["op"]}
    assert e.vera.post(f"/crm/contactos/{otro['id']}/actividades", json=cuerpo).status_code == 404


def test_la_base_aisla_sin_filtros_en_el_codigo(e, de_vera, base):
    for quien, alcance, ve in (
        (e.vera, "equipo", True),
        (e.ajeno, "equipo", False),
        (e.vera, str(uuid.uuid4()), False),
    ):
        with base(quien, alcance) as db:
            for tabla in TABLAS:
                assert (db.scalar(text(f"SELECT count(*) FROM {tabla}")) > 0) is ve, (tabla, alcance)  # noqa: S608


@pytest.mark.parametrize("sentencia", ["UPDATE actividades SET texto = 'x'", "DELETE FROM actividades"])
def test_la_historia_no_se_reescribe(e, de_vera, base, sentencia):
    with pytest.raises(ProgrammingError, match="permission denied"), base(e.vera) as db:
        db.execute(text(sentencia))


def test_toda_tabla_tiene_rls_forzado_y_solo_equipo(e, base):
    with base(e.admin) as db:
        filas = db.execute(
            text(
                "SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity,"
                " (SELECT count(*) FROM pg_policies p WHERE p.tablename = c.relname AND p.policyname = 'solo_equipo')"
                " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                " JOIN information_schema.columns i ON i.table_name = c.relname AND i.column_name = 'organization_id'"
                " WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relname <> 'bitacora_seguridad'"
            )
        ).all()
    assert {f[0] for f in filas} == TABLAS_DE_EMPRESA | TABLAS, "Hay una tabla de empresa sin declarar"
    for tabla, forzado, solo_equipo in filas:
        assert forzado and (tabla not in TABLAS or solo_equipo == 1), tabla


def test_toda_ruta_pide_permiso_y_confirma_antes_de_responder():
    from crm import captacion, contactos, correos, inicio, oportunidades, tareas

    rutas = [r for m in (captacion, contactos, correos, inicio, oportunidades, tareas) for r in m.router.routes]
    assert len(rutas) >= 24
    for ruta in rutas:
        guardias = [d for d in ruta.dependant.dependencies if hasattr(d.call, "permiso")]
        assert len(guardias) == 1, ruta.path
        assert guardias[0].scope == "function", f"{ruta.path} responde antes de confirmar"
    assert [r.path for r in captacion.publico.routes] == ["/captacion"], "la única sin sesión"


def test_los_datos_de_prueba_no_tocan_una_base_con_empresas(e):
    from crm.demo import sembrar

    with pytest.raises(SystemExit):
        sembrar()
