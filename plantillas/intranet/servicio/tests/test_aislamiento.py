"""Lo que la base impide aunque la API falle."""

from uuid import UUID, uuid4

import pytest
from ayudas import base, pedir_tramite, publicar, subir
from nucleo.catalogo_tablas import TABLAS_DE_EMPRESA
from sqlalchemy import text

TABLAS = "fichas documentos versiones_documento tramites pasos_tramite comunicados lecturas_comunicado".split()


@pytest.mark.parametrize("tabla", TABLAS)
def test_otra_empresa_y_una_persona_externa_no_ven_nada(tabla, elena, marco, persona):
    q = persona(area="Ventas")
    subir(q)
    pedir_tramite(q)
    c = publicar(elena, pide_confirmar=True).json()
    q.post(f"/intranet/comunicados/{c['id']}/confirmar")
    cuenta = text(f"SELECT count(*) FROM {tabla}")  # noqa: S608
    with base() as db:
        assert db.scalar(cuenta) > 0
    with base(org=uuid4()) as db:
        assert db.scalar(cuenta) == 0
    for alcance in (str(uuid4()), None):
        with base(alcance=alcance) as db:
            assert db.scalar(cuenta) == 0


def test_toda_tabla_tiene_rls_forzado(motor_dueno, elena):
    with motor_dueno.connect() as c:
        filas = c.execute(
            text(
                "SELECT c.relname, c.relforcerowsecurity FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid"
                " WHERE c.relkind = 'r' AND c.relnamespace = 'public'::regnamespace AND a.attname = 'organization_id'"
            )
        ).all()
    con_empresa = {n: f for n, f in filas if n != "bitacora_seguridad"}
    assert set(con_empresa) == TABLAS_DE_EMPRESA | set(TABLAS)
    assert all(con_empresa.values())


def test_queda_en_auditoria(elena):
    d = subir(elena).json()
    with base() as db:
        acciones = db.scalars(text("SELECT accion FROM auditoria WHERE entidad_id = :d"), {"d": UUID(d["id"])}).all()
    assert acciones == ["documento.subir_version"]


def test_sin_sesion_no_hay_nada(http):
    from conftest import app

    for ruta in ("/intranet/resumen", "/intranet/personas", "/intranet/tramites", "/intranet/buscar?q=ab", "/miembros"):
        assert http.get(ruta).status_code == 401
    assert app.title == "Intranet"


def test_instalar_no_toca_una_base_con_empresa(elena):
    from intranet.instalar import instalar

    with pytest.raises(SystemExit, match="ya tiene una empresa"):
        instalar("20100000001", "Otra", "a@demo.example.com", "A")
