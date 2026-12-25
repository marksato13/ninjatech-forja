"""Rebanada 2: refresco con rotación, tiempos de sesión, freno, reautenticación y cambio de factores."""

import pyotp
from conftest import CLAVE, RELOJ, cabeceras, correo_aleatorio, ruc_aleatorio
from sqlalchemy import text

from nucleo.db import transaccion


def _sql(sql: str, **params) -> None:
    with transaccion() as db:
        db.execute(text(sql), params)


def _sesion_de(token: str) -> str:
    import jwt

    return jwt.decode(token, options={"verify_signature": False})["sid"]


# ---- Refresco ------------------------------------------------------------


def test_refresco_rota_y_el_reuso_revoca_la_sesion(cliente_http, sesiones, nueva_empresa):
    _, token, _ = nueva_empresa()
    primero = sesiones.refresco[token]
    r = cliente_http.post("/auth/refrescar", json={"token_refresco": primero})
    assert r.status_code == 200
    nuevo_acceso, segundo = r.json()["token_acceso"], r.json()["token_refresco"]
    assert segundo != primero
    assert cliente_http.get("/auth/yo", headers=cabeceras(nuevo_acceso)).status_code == 200
    # Alguien reusa el primero: se revoca la sesión entera, también lo recién emitido.
    assert cliente_http.post("/auth/refrescar", json={"token_refresco": primero}).status_code == 401
    assert cliente_http.get("/auth/yo", headers=cabeceras(nuevo_acceso)).status_code == 401
    assert cliente_http.post("/auth/refrescar", json={"token_refresco": segundo}).status_code == 401


def test_refresco_no_pasa_el_vencimiento_absoluto(cliente_http, sesiones, nueva_empresa):
    _, token, _ = nueva_empresa()
    _sql("UPDATE sesiones SET vence_en = now() - interval '1 second' WHERE id = :s", s=_sesion_de(token))
    assert cliente_http.post("/auth/refrescar", json={"token_refresco": sesiones.refresco[token]}).status_code == 401
    assert cliente_http.get("/auth/yo", headers=cabeceras(token)).status_code == 401


def test_sesion_inactiva_muere(cliente_http, sesiones, nueva_empresa):
    _, token, _ = nueva_empresa()
    _sql("UPDATE sesiones SET ultima_actividad = now() - interval '2 hours' WHERE id = :s", s=_sesion_de(token))
    assert cliente_http.get("/auth/yo", headers=cabeceras(token)).status_code == 401
    assert cliente_http.post("/auth/refrescar", json={"token_refresco": sesiones.refresco[token]}).status_code == 401


def test_refresco_tras_salir_no_vale(cliente_http, sesiones, nueva_empresa):
    _, token, _ = nueva_empresa()
    cliente_http.post("/auth/salir", headers=cabeceras(token))
    assert cliente_http.post("/auth/refrescar", json={"token_refresco": sesiones.refresco[token]}).status_code == 401


# ---- Reautenticación -----------------------------------------------------


def test_operaciones_sensibles_piden_reautenticacion(cliente_http, sesiones, nueva_empresa):
    org, _, correo = nueva_empresa()
    token = sesiones.entrar(correo, reautenticar=False)
    invitacion = {"correo": correo_aleatorio(), "nombre": "Nuevo Miembro", "rol": "usuario"}
    r = cliente_http.post("/miembros", headers=cabeceras(token, org), json=invitacion)
    assert r.status_code == 403 and r.headers["X-Reautenticacion"] == "requerida"
    # Leer no la pide.
    assert cliente_http.get("/miembros", headers=cabeceras(token, org)).status_code == 200
    sesiones.reautenticar(correo, token)
    assert cliente_http.post("/miembros", headers=cabeceras(token, org), json=invitacion).status_code == 201


def test_reautenticacion_vieja_no_vale(cliente_http, sesiones, nueva_empresa):
    org, token, _ = nueva_empresa()
    _sql("UPDATE sesiones SET reautenticada_en = now() - interval '10 minutes' WHERE id = :s", s=_sesion_de(token))
    r = cliente_http.post(
        "/miembros",
        headers=cabeceras(token, org),
        json={"correo": correo_aleatorio(), "nombre": "Otro Miembro", "rol": "usuario"},
    )
    assert r.status_code == 403


def test_reautenticacion_con_datos_malos(cliente_http, sesiones, nueva_empresa):
    _, token, correo = nueva_empresa()
    h = cabeceras(token)
    assert (
        cliente_http.post(
            "/auth/reautenticar", headers=h, json={"clave": "mala-mala-mala", "codigo": sesiones.codigo(correo)}
        ).status_code
        == 401
    )
    assert (
        cliente_http.post("/auth/reautenticar", headers=h, json={"clave": CLAVE, "codigo": "000000"}).status_code == 401
    )


def test_crear_organizacion_pide_reautenticacion(cliente_http, sesiones, admin_plataforma):
    _sql("UPDATE sesiones SET reautenticada_en = NULL WHERE id = :s", s=_sesion_de(admin_plataforma))
    try:
        r = cliente_http.post(
            "/plataforma/organizaciones",
            headers=cabeceras(admin_plataforma),
            json={
                "razon_social": "Sin Reauth SAC",
                "ruc": ruc_aleatorio(),
                "admin_correo": correo_aleatorio(),
                "admin_nombre": "X Y",
            },
        )
        assert r.status_code == 403
    finally:
        _sql("UPDATE sesiones SET reautenticada_en = now() WHERE id = :s", s=_sesion_de(admin_plataforma))


# ---- Freno de intentos ---------------------------------------------------


def test_cinco_claves_malas_frenan_la_cuenta_sin_revelarlo(cliente_http, nueva_empresa):
    _, _, correo = nueva_empresa()
    for _ in range(5):
        assert (
            cliente_http.post("/auth/entrar", json={"correo": correo, "clave": "clave-equivocada"}).status_code == 401
        )
    r = cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE})
    assert r.status_code == 401
    assert r.json() == cliente_http.post("/auth/entrar", json={"correo": correo_aleatorio(), "clave": CLAVE}).json()


def test_entrar_con_clave_no_limpia_el_contador_de_codigos(cliente_http, sesiones, nueva_empresa):
    _, _, correo = nueva_empresa()

    def preauth():
        return cabeceras(
            cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE}).json()["token_preautenticacion"]
        )

    pre = preauth()
    for _ in range(3):
        assert cliente_http.post("/auth/mfa/verificar", headers=pre, json={"codigo": "000000"}).status_code == 401
    pre = preauth()  # clave correcta otra vez
    for _ in range(2):
        assert cliente_http.post("/auth/mfa/verificar", headers=pre, json={"codigo": "000000"}).status_code == 401
    r = cliente_http.post("/auth/mfa/verificar", headers=pre, json={"codigo": sesiones.codigo(correo)})
    assert r.status_code == 429


# ---- Sesiones propias ----------------------------------------------------


def test_ver_y_cerrar_mis_otras_sesiones(cliente_http, sesiones, nueva_empresa):
    _, token_1, correo = nueva_empresa()
    token_2 = sesiones.entrar(correo, reautenticar=False)
    lista = cliente_http.get("/auth/sesiones", headers=cabeceras(token_1)).json()
    assert {s["id"] for s in lista} >= {_sesion_de(token_1), _sesion_de(token_2)}
    assert [s["actual"] for s in lista if s["id"] == _sesion_de(token_1)] == [True]
    assert cliente_http.post("/auth/sesiones/cerrar-otras", headers=cabeceras(token_1)).status_code == 204
    assert cliente_http.get("/auth/yo", headers=cabeceras(token_2)).status_code == 401
    assert cliente_http.get("/auth/yo", headers=cabeceras(token_1)).status_code == 200


def test_no_se_cierra_la_sesion_de_otro(cliente_http, nueva_empresa):
    _, token_a, _ = nueva_empresa()
    _, token_b, _ = nueva_empresa()
    r = cliente_http.post(f"/auth/sesiones/{_sesion_de(token_b)}/cerrar", headers=cabeceras(token_a))
    assert r.status_code == 404
    assert cliente_http.get("/auth/yo", headers=cabeceras(token_b)).status_code == 200


# ---- Cambio de factores --------------------------------------------------


def test_cambiar_clave_pide_reautenticacion_y_cierra_las_demas(cliente_http, sesiones, nueva_empresa):
    _, token, correo = nueva_empresa()
    otra = sesiones.entrar(correo, reautenticar=False)
    nueva = {"clave_nueva": "otra-clave-bien-larga-456"}
    assert cliente_http.post("/auth/clave", headers=cabeceras(otra), json=nueva).status_code == 403
    assert cliente_http.post("/auth/clave", headers=cabeceras(token), json=nueva).status_code == 204
    assert cliente_http.get("/auth/yo", headers=cabeceras(otra)).status_code == 401
    assert cliente_http.post("/auth/entrar", json={"correo": correo, "clave": CLAVE}).status_code == 401
    assert cliente_http.post("/auth/entrar", json={"correo": correo, "clave": nueva["clave_nueva"]}).status_code == 200


def test_cambiar_mfa_rige_solo_al_confirmar(cliente_http, sesiones, nueva_empresa):
    _, token, correo = nueva_empresa()
    r = cliente_http.post("/auth/mfa/cambiar", headers=cabeceras(token))
    assert r.status_code == 200
    secreto_nuevo = r.json()["secreto"]
    # Hasta confirmar, el factor viejo sigue valiendo.
    sesiones.reautenticar(correo, token)
    malo = cliente_http.post("/auth/mfa/confirmar-cambio", headers=cabeceras(token), json={"codigo": "000000"})
    assert malo.status_code == 401
    bueno = cliente_http.post(
        "/auth/mfa/confirmar-cambio", headers=cabeceras(token), json={"codigo": RELOJ.codigo_nuevo(secreto_nuevo)}
    )
    assert bueno.status_code == 204
    viejo = sesiones.secretos[correo]
    sesiones.secretos[correo] = secreto_nuevo
    r = cliente_http.post(
        "/auth/reautenticar", headers=cabeceras(token), json={"clave": CLAVE, "codigo": RELOJ.codigo_nuevo(viejo)}
    )
    assert r.status_code == 401
    sesiones.reautenticar(correo, token)
    assert pyotp.TOTP(secreto_nuevo).now()  # el secreto nuevo es un TOTP válido


def test_cambiar_mfa_sin_reautenticacion_no_se_puede(cliente_http, sesiones, nueva_empresa):
    _, _, correo = nueva_empresa()
    token = sesiones.entrar(correo, reautenticar=False)
    assert cliente_http.post("/auth/mfa/cambiar", headers=cabeceras(token)).status_code == 403
