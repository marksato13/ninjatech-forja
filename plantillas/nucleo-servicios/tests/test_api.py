"""Pruebas de punta a punta por HTTP: MFA, 404 entre empresas, permisos y revocación."""

from conftest import CLAVE, cabeceras, correo_aleatorio, ruc_aleatorio
from fastapi.routing import APIRoute
from sqlalchemy import text

from nucleo.app import app


def _crear_cliente(http, token, org, ruc=None):
    return http.post(
        "/clientes", headers=cabeceras(token, org), json={"ruc": ruc or ruc_aleatorio(), "razon_social": "Cliente SAC"}
    )


# ---- Autenticación -----------------------------------------------------


def test_la_clave_sola_no_da_acceso(cliente_http, sesiones, nueva_empresa):
    org, _, correo = nueva_empresa()
    r = cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE})
    pre = r.json()["token_preautenticacion"]
    assert r.json()["paso"] == "verificar_mfa"
    assert cliente_http.get("/clientes", headers=cabeceras(pre, org)).status_code == 401
    assert cliente_http.get("/auth/yo", headers=cabeceras(pre)).status_code == 401


def test_usuario_nuevo_debe_inscribir_mfa(cliente_http, sesiones, admin_plataforma):
    correo = correo_aleatorio()
    r = cliente_http.post(
        "/plataforma/organizaciones",
        headers=cabeceras(admin_plataforma),
        json={"razon_social": "Otra SAC", "ruc": ruc_aleatorio(), "admin_correo": correo, "admin_nombre": "Nuevo"},
    )
    sesiones.activar(r.json()["token_activacion"])
    r = cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE})
    assert r.json()["paso"] == "inscribir_mfa"


def test_mismo_error_para_correo_inexistente_y_clave_mala(cliente_http, nueva_empresa):
    _, _, correo = nueva_empresa()
    mala = cliente_http.post("/auth/entrar", json={"correo": correo, "clave": "otra-clave-cualquiera"})
    nadie = cliente_http.post("/auth/entrar", json={"correo": correo_aleatorio(), "clave": "otra-clave-cualquiera"})
    assert mala.status_code == nadie.status_code == 401
    assert mala.json() == nadie.json()


def test_codigo_mfa_no_se_reusa(cliente_http, sesiones, nueva_empresa):
    from conftest import RELOJ

    _, _, correo = nueva_empresa()
    # El último código usado es el del paso actual del reloj (la reautenticación).
    codigo = RELOJ.codigo_actual(sesiones.secretos[correo])
    pre = cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE}).json()["token_preautenticacion"]
    r = cliente_http.post("/auth/mfa/verificar", headers=cabeceras(pre), json={"codigo": codigo})
    assert r.status_code == 401


def test_salir_invalida_el_token_en_el_servidor(cliente_http, nueva_empresa):
    org, token, _ = nueva_empresa()
    assert cliente_http.get("/auth/yo", headers=cabeceras(token)).status_code == 200
    assert cliente_http.post("/auth/salir", headers=cabeceras(token)).status_code == 204
    assert cliente_http.get("/auth/yo", headers=cabeceras(token)).status_code == 401


def test_token_alterado_o_sin_firma_se_rechaza(cliente_http, nueva_empresa):
    import jwt

    _, token, _ = nueva_empresa()
    datos = jwt.decode(token, options={"verify_signature": False})
    sin_firma = jwt.encode(datos, key="", algorithm="none")
    otra_clave = jwt.encode(datos, key="x" * 40, algorithm="HS256")
    for t in (sin_firma, otra_clave, token[:-3] + "abc"):
        assert cliente_http.get("/auth/yo", headers=cabeceras(t)).status_code == 401


def test_activacion_no_se_reusa(cliente_http, admin_plataforma):
    r = cliente_http.post(
        "/plataforma/organizaciones",
        headers=cabeceras(admin_plataforma),
        json={
            "razon_social": "Tercera SAC",
            "ruc": ruc_aleatorio(),
            "admin_correo": correo_aleatorio(),
            "admin_nombre": "X Y",
        },
    )
    tok = r.json()["token_activacion"]
    assert cliente_http.post("/auth/activar", json={"token": tok, "clave": CLAVE}).status_code == 204
    assert cliente_http.post("/auth/activar", json={"token": tok, "clave": CLAVE + "x"}).status_code == 400


# ---- Aislamiento entre empresas ----------------------------------------


def test_cliente_de_otra_empresa_da_404(cliente_http, nueva_empresa):
    org_a, token_a, _ = nueva_empresa()
    org_b, token_b, _ = nueva_empresa()
    cli_a = _crear_cliente(cliente_http, token_a, org_a).json()["id"]
    # B pide el cliente de A desde su propia empresa: 404, igual que uno inexistente.
    assert cliente_http.get(f"/clientes/{cli_a}", headers=cabeceras(token_b, org_b)).status_code == 404
    # B intenta elegir la empresa de A: 404, no confirma que exista.
    assert cliente_http.get(f"/clientes/{cli_a}", headers=cabeceras(token_b, org_a)).status_code == 404
    assert cliente_http.get("/clientes", headers=cabeceras(token_b, org_a)).status_code == 404
    # Y la lista de B no lo incluye.
    ids = {c["id"] for c in cliente_http.get("/clientes", headers=cabeceras(token_b, org_b)).json()}
    assert cli_a not in ids


def test_sin_empresa_elegida_da_404(cliente_http, nueva_empresa):
    _, token, _ = nueva_empresa()
    assert cliente_http.get("/clientes", headers=cabeceras(token)).status_code == 404
    assert (
        cliente_http.get("/clientes", headers={**cabeceras(token), "X-Organizacion": "no-es-uuid"}).status_code == 404
    )


def test_admin_de_plataforma_no_lee_datos_de_negocio(cliente_http, admin_plataforma, nueva_empresa):
    org, _, _ = nueva_empresa()
    assert cliente_http.get("/clientes", headers=cabeceras(admin_plataforma, org)).status_code == 404


def test_no_se_acepta_organization_id_en_el_cuerpo(cliente_http, nueva_empresa):
    org_a, token_a, _ = nueva_empresa()
    org_b, _, _ = nueva_empresa()
    r = cliente_http.post(
        "/clientes",
        headers=cabeceras(token_a, org_a),
        json={"ruc": ruc_aleatorio(), "razon_social": "Intruso", "organization_id": org_b},
    )
    assert r.status_code == 422


def test_mismo_ruc_en_dos_empresas_es_valido(cliente_http, nueva_empresa):
    org_a, token_a, _ = nueva_empresa()
    org_b, token_b, _ = nueva_empresa()
    ruc = ruc_aleatorio()
    assert _crear_cliente(cliente_http, token_a, org_a, ruc).status_code == 201
    assert _crear_cliente(cliente_http, token_b, org_b, ruc).status_code == 201
    assert _crear_cliente(cliente_http, token_a, org_a, ruc).status_code == 409


# ---- Permisos y revocación ---------------------------------------------


def test_usuario_no_administra_miembros_ni_lee_auditoria(cliente_http, nueva_empresa, miembro, motor_dueno):
    org, token_admin, _ = nueva_empresa()
    _, token_usuario = miembro(org, token_admin, "usuario")
    h = cabeceras(token_usuario, org)
    assert cliente_http.get("/clientes", headers=h).status_code == 200
    assert cliente_http.get("/miembros", headers=h).status_code == 403
    assert cliente_http.get("/auditoria", headers=h).status_code == 403
    r = cliente_http.post("/miembros", headers=h, json={"correo": correo_aleatorio(), "nombre": "Xx", "rol": "admin"})
    assert r.status_code == 403
    with motor_dueno.connect() as c:
        negados = c.scalar(
            text(
                "SELECT count(*) FROM bitacora_seguridad WHERE evento = 'autorizacion'"
                " AND resultado = 'negado' AND organization_id = :o"
            ),
            {"o": org},
        )
    assert negados >= 3


def test_desactivar_rige_en_la_peticion_siguiente(cliente_http, nueva_empresa, miembro):
    org, token_admin, _ = nueva_empresa()
    membresia, token_usuario = miembro(org, token_admin, "usuario")
    assert cliente_http.get("/clientes", headers=cabeceras(token_usuario, org)).status_code == 200
    r = cliente_http.post(f"/miembros/{membresia}/desactivar", headers=cabeceras(token_admin, org))
    assert r.status_code == 200
    # Mismo token, sin esperar a que venza.
    assert cliente_http.get("/clientes", headers=cabeceras(token_usuario, org)).status_code == 404


def test_cambio_de_rol_rige_en_la_peticion_siguiente(cliente_http, nueva_empresa, miembro):
    org, token_admin, _ = nueva_empresa()
    membresia, token_otro = miembro(org, token_admin, "admin")
    assert cliente_http.get("/miembros", headers=cabeceras(token_otro, org)).status_code == 200
    r = cliente_http.patch(f"/miembros/{membresia}/rol", headers=cabeceras(token_admin, org), json={"rol": "usuario"})
    assert r.status_code == 200
    assert cliente_http.get("/miembros", headers=cabeceras(token_otro, org)).status_code == 403


def test_nadie_cambia_ni_desactiva_su_propia_membresia(cliente_http, nueva_empresa):
    org, token_admin, _ = nueva_empresa()
    propia = next(m for m in cliente_http.get("/miembros", headers=cabeceras(token_admin, org)).json())
    h = cabeceras(token_admin, org)
    assert (
        cliente_http.patch(f"/miembros/{propia['membresia_id']}/rol", headers=h, json={"rol": "usuario"}).status_code
        == 409
    )
    assert cliente_http.post(f"/miembros/{propia['membresia_id']}/desactivar", headers=h).status_code == 409


def test_membresia_de_otra_empresa_da_404(cliente_http, nueva_empresa, miembro):
    org_a, token_a, _ = nueva_empresa()
    org_b, token_b, _ = nueva_empresa()
    membresia_a, _ = miembro(org_a, token_a, "usuario")
    r = cliente_http.post(f"/miembros/{membresia_a}/desactivar", headers=cabeceras(token_b, org_b))
    assert r.status_code == 404


def test_solo_plataforma_crea_organizaciones(cliente_http, nueva_empresa):
    _, token_admin_empresa, _ = nueva_empresa()
    r = cliente_http.post(
        "/plataforma/organizaciones",
        headers=cabeceras(token_admin_empresa),
        json={
            "razon_social": "No SAC",
            "ruc": ruc_aleatorio(),
            "admin_correo": correo_aleatorio(),
            "admin_nombre": "No No",
        },
    )
    assert r.status_code == 403


# ---- Auditoría ---------------------------------------------------------


def test_toda_mutacion_queda_en_auditoria(cliente_http, nueva_empresa, miembro):
    org, token_admin, _ = nueva_empresa()
    cli = _crear_cliente(cliente_http, token_admin, org).json()["id"]
    membresia, _ = miembro(org, token_admin, "usuario")
    cliente_http.post(f"/miembros/{membresia}/desactivar", headers=cabeceras(token_admin, org))
    registros = cliente_http.get("/auditoria", headers=cabeceras(token_admin, org)).json()
    acciones = {(r["accion"], r["entidad_id"]) for r in registros}
    assert ("cliente.crear", cli) in acciones
    assert ("miembro.invitar", membresia) in acciones
    assert ("miembro.desactivar", membresia) in acciones
    assert ("organizacion.crear", org) in acciones
    assert all(r["peticion_id"] for r in registros)


def test_auditoria_de_otra_empresa_no_se_ve(cliente_http, nueva_empresa):
    org_a, token_a, _ = nueva_empresa()
    org_b, token_b, _ = nueva_empresa()
    cli_a = _crear_cliente(cliente_http, token_a, org_a).json()["id"]
    registros_b = cliente_http.get("/auditoria", headers=cabeceras(token_b, org_b)).json()
    assert cli_a not in {r["entidad_id"] for r in registros_b}


# ---- Cada ruta protegida declara su control -----------------------------

PUBLICAS = {"/auth/entrar", "/auth/activar", "/auth/mfa/inscribir", "/auth/mfa/verificar", "/auth/refrescar", "/salud"}


def _rutas_api(rutas):
    """Recorre también los routers incluidos, que esta versión de FastAPI guarda aparte."""
    for ruta in rutas:
        if isinstance(ruta, APIRoute):
            yield ruta
        elif hasattr(ruta, "original_router"):
            yield from _rutas_api(ruta.original_router.routes)


def _llamadas(dependant):
    for d in dependant.dependencies:
        yield d.call
        yield from _llamadas(d)


def test_toda_ruta_protegida_declara_permiso_o_identidad():
    from nucleo.auth.guardia import identidad, requiere_plataforma

    rutas = list(_rutas_api(app.routes))
    # Si el recorrido deja de ver los routers, la prueba no comprobaría nada.
    assert len(rutas) >= 20, f"Solo se encontraron {len(rutas)} rutas"
    for ruta in rutas:
        if ruta.path in PUBLICAS:
            continue
        llamadas = list(_llamadas(ruta.dependant))
        con_permiso = any(hasattr(c, "permiso") for c in llamadas)
        assert con_permiso or requiere_plataforma in llamadas or identidad in llamadas, (
            f"{ruta.methods} {ruta.path} no pasa por la guardia"
        )
        for d in ruta.dependant.dependencies:
            if hasattr(d.call, "permiso"):
                # Sin esto FastAPI responde antes del commit y un fallo al confirmar parecería un éxito.
                assert d.scope == "function", f"{ruta.methods} {ruta.path} responde antes de confirmar"
        if ruta.path.startswith(("/clientes", "/miembros", "/auditoria")):
            assert con_permiso, f"{ruta.path} es de empresa y no declara permiso"
        if ruta.path.startswith("/miembros") and ruta.methods & {"POST", "PATCH"}:
            assert any(getattr(c, "reautenticacion", False) for c in llamadas), (
                f"{ruta.methods} {ruta.path} cambia miembros sin pedir reautenticación"
            )
