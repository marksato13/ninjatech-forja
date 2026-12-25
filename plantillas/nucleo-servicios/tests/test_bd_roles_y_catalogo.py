"""Controles sobre el catálogo de PostgreSQL, no sobre lo que dice el repositorio (T-12)."""

from sqlalchemy import text

from nucleo.catalogo_tablas import TABLAS_DE_EMPRESA, TABLAS_GLOBALES
from nucleo.db import motor


def test_rol_de_la_app_no_salta_rls_ni_es_dueno():
    with motor().connect() as c:
        rol, superu, bypass = c.execute(
            text("SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
        duenas = c.scalar(
            text("SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user")
        )
    assert superu is False, f"{rol} es superusuario"
    assert bypass is False, f"{rol} tiene BYPASSRLS"
    assert duenas == 0, f"{rol} es dueño de {duenas} tablas"


def test_toda_tabla_esta_clasificada_y_las_de_empresa_tienen_rls_forzado_y_politica():
    with motor().connect() as c:
        filas = c.execute(
            text(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                       (SELECT count(*) FROM pg_policies p WHERE p.schemaname = 'public' AND p.tablename = c.relname)
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
                """
            )
        ).all()
    tablas = {nombre: (rls, forzado, politicas) for nombre, rls, forzado, politicas in filas}
    sin_clasificar = set(tablas) - TABLAS_DE_EMPRESA - TABLAS_GLOBALES
    assert not sin_clasificar, f"Tablas sin clasificar en catalogo_tablas.py: {sin_clasificar}"
    for tabla in TABLAS_DE_EMPRESA:
        assert tabla in tablas, f"{tabla} está en el catálogo pero no en la base"
        rls, forzado, politicas = tablas[tabla]
        assert rls and forzado, f"{tabla}: RLS activado={rls}, forzado={forzado}"
        assert politicas > 0, f"{tabla}: sin políticas"


def test_las_tablas_de_empresa_tienen_organization_id_no_nulo():
    with motor().connect() as c:
        filas = dict(
            c.execute(
                text(
                    "SELECT table_name, is_nullable FROM information_schema.columns"
                    " WHERE table_schema = 'public' AND column_name = 'organization_id'"
                )
            ).all()
        )
    for tabla in TABLAS_DE_EMPRESA:
        assert filas.get(tabla) == "NO", f"{tabla}: organization_id falta o admite NULL"
