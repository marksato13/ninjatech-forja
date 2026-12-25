"""Aislamiento en la base, con el rol de la aplicación. Matriz de T-12."""

import uuid

import pytest
from conftest import correo_aleatorio, ruc_aleatorio
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from nucleo.config import configuracion
from nucleo.db import EQUIPO, transaccion


@pytest.fixture
def dos_empresas():
    """Empresas A y B, un usuario en cada una y un cliente en cada una."""
    datos = {}
    for nombre in ("A", "B"):
        org, usr = uuid.uuid4(), uuid.uuid4()
        with transaccion(organizacion=org, usuario=usr, alcance=EQUIPO) as db:
            db.execute(
                text("INSERT INTO organizaciones (id, razon_social, ruc) VALUES (:o, :n, :r)"),
                {"o": org, "n": f"Empresa {nombre}", "r": ruc_aleatorio()},
            )
            db.execute(
                text("INSERT INTO usuarios (id, correo, nombre, estado) VALUES (:u, :c, 'X', 'activo')"),
                {"u": usr, "c": correo_aleatorio()},
            )
            db.execute(
                text("INSERT INTO membresias (organization_id, usuario_id, rol) VALUES (:o, :u, 'admin')"),
                {"o": org, "u": usr},
            )
            cli = db.scalar(
                text(
                    "INSERT INTO clientes (organization_id, ruc, razon_social, creado_por)"
                    " VALUES (:o, :r, :n, :u) RETURNING id"
                ),
                {"o": org, "r": ruc_aleatorio(), "n": f"Cliente de {nombre}", "u": usr},
            )
        datos[nombre] = {"org": org, "usr": usr, "cliente": cli}
    return datos


def test_rls_sin_filtro_en_el_codigo(dos_empresas):
    """Aunque al código le falte el WHERE organization_id, la base no entrega filas ajenas."""
    a, b = dos_empresas["A"], dos_empresas["B"]
    with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
        ids = set(db.scalars(text("SELECT id FROM clientes")))
        orgs = set(db.scalars(text("SELECT DISTINCT organization_id FROM clientes")))
    assert a["cliente"] in ids
    assert b["cliente"] not in ids
    assert orgs == {a["org"]}


def test_actualizar_fila_ajena_no_afecta_nada(dos_empresas):
    a, b = dos_empresas["A"], dos_empresas["B"]
    with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
        r = db.execute(text("UPDATE clientes SET razon_social = 'hackeado' WHERE id = :id"), {"id": b["cliente"]})
        assert r.rowcount == 0
    with transaccion(organizacion=b["org"], usuario=b["usr"], alcance=EQUIPO) as db:
        assert (
            db.scalar(text("SELECT razon_social FROM clientes WHERE id = :id"), {"id": b["cliente"]}) == "Cliente de B"
        )


def test_borrar_no_esta_concedido(dos_empresas):
    a = dos_empresas["A"]
    with pytest.raises(ProgrammingError, match="permission denied"):
        with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
            db.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": a["cliente"]})


def test_insertar_con_otra_empresa_da_error(dos_empresas):
    a, b = dos_empresas["A"], dos_empresas["B"]
    with pytest.raises(ProgrammingError, match="row-level security"):
        with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
            db.execute(
                text("INSERT INTO clientes (organization_id, ruc, razon_social, creado_por) VALUES (:o, :r, 'x', :u)"),
                {"o": b["org"], "r": ruc_aleatorio(), "u": a["usr"]},
            )


def test_mover_fila_a_otra_empresa_da_error(dos_empresas):
    a, b = dos_empresas["A"], dos_empresas["B"]
    with pytest.raises(ProgrammingError, match="row-level security"):
        with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
            db.execute(
                text("UPDATE clientes SET organization_id = :b WHERE id = :id"), {"b": b["org"], "id": a["cliente"]}
            )


def test_sin_contexto_da_error_y_no_filas(dos_empresas):
    with pytest.raises(DBAPIError):
        with transaccion() as db:  # app.current_org vacío
            db.execute(text("SELECT id FROM clientes")).all()
    motor = create_engine(configuracion().database_url.get_secret_value())
    try:
        with pytest.raises(DBAPIError, match="unrecognized configuration parameter"):
            with motor.connect() as c:  # conexión nueva, sin set_config alguno
                c.execute(text("SELECT id FROM clientes")).all()
    finally:
        motor.dispose()


def test_conexion_reusada_no_hereda_la_empresa(dos_empresas):
    """Pool de una sola conexión: lo de A no queda pegado para la transacción siguiente."""
    a, b = dos_empresas["A"], dos_empresas["B"]
    motor = create_engine(configuracion().database_url.get_secret_value(), pool_size=1, max_overflow=0)
    try:
        with motor.begin() as c:
            c.execute(
                text(
                    "SELECT set_config('app.current_org', :o, true), set_config('app.current_alcance', 'equipo', true)"
                ),
                {"o": str(a["org"])},
            )
            pid_a = c.scalar(text("SELECT pg_backend_pid()"))
            assert a["cliente"] in set(c.scalars(text("SELECT id FROM clientes")))
        with pytest.raises(DBAPIError):
            with motor.begin() as c:
                assert c.scalar(text("SELECT pg_backend_pid()")) == pid_a
                c.execute(text("SELECT id FROM clientes")).all()
        with motor.begin() as c:
            assert c.scalar(text("SELECT pg_backend_pid()")) == pid_a
            c.execute(
                text(
                    "SELECT set_config('app.current_org', :o, true), set_config('app.current_alcance', 'equipo', true)"
                ),
                {"o": str(b["org"])},
            )
            ids = set(c.scalars(text("SELECT id FROM clientes")))
        assert b["cliente"] in ids and a["cliente"] not in ids
    finally:
        motor.dispose()


def test_membresias_ajenas_no_se_ven(dos_empresas):
    a, b = dos_empresas["A"], dos_empresas["B"]
    with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
        orgs = set(db.scalars(text("SELECT organization_id FROM membresias")))
    assert orgs == {a["org"]}
    # Solo con el usuario fijado (antes de elegir empresa): sus propias membresías y nada más.
    with transaccion(usuario=b["usr"]) as db:
        filas = db.execute(text("SELECT organization_id, usuario_id FROM membresias")).all()
    assert filas == [(b["org"], b["usr"])]


def test_auditoria_no_se_edita_ni_con_la_app_ni_con_el_dueno(dos_empresas, motor_dueno):
    a = dos_empresas["A"]
    with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
        reg = db.scalar(
            text(
                "INSERT INTO auditoria (organization_id, actor_id, accion, entidad, entidad_id, peticion_id)"
                " VALUES (:o, :u, 'prueba', 'cliente', :c, 'p1') RETURNING id"
            ),
            {"o": a["org"], "u": a["usr"], "c": a["cliente"]},
        )
    with pytest.raises(ProgrammingError, match="permission denied"):
        with transaccion(organizacion=a["org"], usuario=a["usr"], alcance=EQUIPO) as db:
            db.execute(text("UPDATE auditoria SET accion = 'otra' WHERE id = :id"), {"id": reg})
    # El dueño también está sometido a RLS (FORCE) y no hay política de UPDATE ni DELETE:
    # no toca ninguna fila. TRUNCATE no pasa por RLS y lo para el disparador.
    with motor_dueno.begin() as c:
        c.execute(
            text("SELECT set_config('app.current_org', :o, true), set_config('app.current_alcance', 'equipo', true)"),
            {"o": str(a["org"])},
        )
        assert c.execute(text("UPDATE auditoria SET accion = 'otra' WHERE id = :id"), {"id": reg}).rowcount == 0
        assert c.execute(text("DELETE FROM auditoria WHERE id = :id"), {"id": reg}).rowcount == 0
    with pytest.raises(DBAPIError, match="solo admite INSERT"):
        with motor_dueno.begin() as c:
            c.execute(text("TRUNCATE auditoria"))


def test_bitacora_solo_admite_insertar_para_la_app():
    with pytest.raises(ProgrammingError, match="permission denied"):
        with transaccion() as db:
            db.execute(text("SELECT * FROM bitacora_seguridad")).all()
