"""Personas externas: la base solo les entrega lo de su cliente, haga lo que haga el código."""

import uuid

import pytest
from conftest import cabeceras, correo_aleatorio, ruc_aleatorio
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from nucleo.auth.roles import ROL_CLIENTE, conceder, permisos_de
from nucleo.db import EQUIPO, transaccion


@pytest.fixture
def empresa_con_dos_clientes():
    org, usr, externo = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    with transaccion(organizacion=org, usuario=usr, alcance=EQUIPO) as db:
        db.execute(
            text("INSERT INTO organizaciones (id, razon_social, ruc) VALUES (:o, 'Empresa', :r)"),
            {"o": org, "r": ruc_aleatorio()},
        )
        for u in (usr, externo):
            db.execute(
                text("INSERT INTO usuarios (id, correo, nombre, estado) VALUES (:u, :c, 'X', 'activo')"),
                {"u": u, "c": correo_aleatorio()},
            )
        clientes = [
            db.scalar(
                text(
                    "INSERT INTO clientes (organization_id, ruc, razon_social, creado_por)"
                    " VALUES (:o, :r, :n, :u) RETURNING id"
                ),
                {"o": org, "r": ruc_aleatorio(), "n": n, "u": usr},
            )
            for n in ("Uno", "Dos")
        ]
        db.execute(
            text("INSERT INTO membresias (organization_id, usuario_id, rol) VALUES (:o, :u, 'admin')"),
            {"o": org, "u": usr},
        )
        db.execute(
            text(
                "INSERT INTO membresias (organization_id, usuario_id, rol, cliente_id) VALUES (:o, :u, 'cliente', :c)"
            ),
            {"o": org, "u": externo, "c": clientes[0]},
        )
    return {"org": org, "usr": usr, "externo": externo, "uno": clientes[0], "dos": clientes[1]}


def test_un_cliente_solo_ve_su_ficha_y_su_membresia(empresa_con_dos_clientes):
    e = empresa_con_dos_clientes
    with transaccion(organizacion=e["org"], usuario=e["externo"], alcance=e["uno"]) as db:
        assert db.scalars(text("SELECT id FROM clientes")).all() == [e["uno"]]
        assert db.scalars(text("SELECT usuario_id FROM membresias")).all() == [e["externo"]]


def test_sin_alcance_no_se_ve_ningun_cliente(empresa_con_dos_clientes):
    e = empresa_con_dos_clientes
    with transaccion(organizacion=e["org"], usuario=e["usr"]) as db:
        assert db.scalars(text("SELECT id FROM clientes")).all() == []


def test_un_cliente_no_cambia_su_ficha_ni_su_rol(empresa_con_dos_clientes):
    e = empresa_con_dos_clientes
    for sentencia in (
        "UPDATE clientes SET razon_social = 'otro'",
        "UPDATE membresias SET rol = 'admin', cliente_id = NULL",
    ):
        with pytest.raises(ProgrammingError, match="row-level security"):
            with transaccion(organizacion=e["org"], usuario=e["externo"], alcance=e["uno"]) as db:
                db.execute(text(sentencia))


def test_el_rol_cliente_exige_un_cliente_de_la_misma_empresa(empresa_con_dos_clientes):
    e = empresa_con_dos_clientes
    for cliente in (None, uuid.uuid4()):
        with pytest.raises(IntegrityError):
            with transaccion(organizacion=e["org"], usuario=e["usr"], alcance=EQUIPO) as db:
                db.execute(
                    text("UPDATE membresias SET rol = 'cliente', cliente_id = :c WHERE usuario_id = :u"),
                    {"c": cliente, "u": e["usr"]},
                )


def test_por_http_el_rol_cliente_no_puede_nada_del_nucleo_ni_pasar_al_equipo(cliente_http, nueva_empresa, sesiones):
    org, admin, _ = nueva_empresa()
    r = cliente_http.post(
        "/clientes", headers=cabeceras(admin, org), json={"ruc": ruc_aleatorio(), "razon_social": "Cliente SAC"}
    )
    correo = correo_aleatorio("externo")
    # El núcleo no invita personas cliente: eso es de cada plantilla. Aquí se crea a mano.
    m = cliente_http.post(
        "/miembros", headers=cabeceras(admin, org), json={"correo": correo, "nombre": "Externo", "rol": "usuario"}
    )
    sesiones.activar(m.json()["token_activacion"])
    with transaccion(organizacion=uuid.UUID(org), alcance=EQUIPO) as db:
        db.execute(
            text("UPDATE membresias SET rol = 'cliente', cliente_id = :c WHERE id = :m"),
            {"c": r.json()["id"], "m": m.json()["membresia_id"]},
        )
    token = sesiones.entrar(correo)
    for ruta in ("/clientes", "/miembros", "/auditoria"):
        assert cliente_http.get(ruta, headers=cabeceras(token, org)).status_code == 403, ruta
    r = cliente_http.patch(
        f"/miembros/{m.json()['membresia_id']}/rol", headers=cabeceras(admin, org), json={"rol": "usuario"}
    )
    assert r.status_code == 409


def test_conceder_no_acepta_roles_inventados():
    with pytest.raises(ValueError, match="Rol desconocido"):
        conceder("jefe", [])
    assert permisos_de(ROL_CLIENTE) == frozenset()
