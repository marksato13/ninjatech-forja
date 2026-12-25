"""La única puerta: quién entra, quién no y qué se rechaza."""

import time
from urllib.parse import parse_qs, urlsplit

import proveedor
import pytest
from conftest import ORG
from cryptography.hazmat.primitives.asymmetric import rsa

from intranet import sso
from intranet.config import ConfiguracionIntranet, configuracion


def test_primera_entrada_crea_la_cuenta_sin_privilegios(directorio):
    q = directorio.entrar(directorio.alta())
    yo = q.get("/auth/yo").json()
    assert [(m["organizacion_id"], m["rol"]) for m in yo["membresias"]] == [(str(ORG), "usuario")]
    assert directorio.entrar(q.clave).id == q.id


def test_el_primer_administrador_se_enlaza_por_correo(elena):
    assert elena.get("/auth/yo").json()["membresias"][0]["rol"] == "admin"


@pytest.mark.parametrize(
    "ruta", ["/auth/entrar", "/auth/activar", "/auth/reautenticar", "/auth/clave", "/auth/mfa/cambiar", "/clientes"]
)
def test_no_hay_claves_propias(http, ruta):
    assert http.post(ruta, json={}).status_code == 404


@pytest.mark.parametrize(
    "datos",
    [
        {"email": "alguien@otra.example.net"},
        {"email": "alguien@demo.example.com.otra.net"},
        {"email": "@demo.example.com"},
        {"email_verified": False},
        {"email_verified": None},
        {"email_verified": None, "xms_edov": "0"},
        {"email_verified": None, "xms_edov": False},
        {"email": None},
        {"aud": "otra-aplicacion"},
        {"aud": [proveedor.CLIENTE_ID, "otra"], "azp": "otra"},
        {"iss": "https://otro-emisor.example.net"},
        {"exp": int(time.time()) - 3600},
        {"nonce": "otro"},
        {"nonce": None},
    ],
)
def test_cuentas_y_tokens_que_no_valen(directorio, datos):
    r = directorio.completar(directorio.alta(**datos))
    assert r.status_code == 403, r.text
    # El motivo no se le cuenta a quien intenta entrar.
    assert r.json()["detail"] == "Esa cuenta no tiene acceso a la intranet."


def test_firma_de_otra_llave(directorio, monkeypatch):
    monkeypatch.setattr(proveedor, "firmar", _firmar_con(rsa.generate_private_key(65537, 2048), kid="demo"))
    assert directorio.completar("elena").status_code == 403


def test_llave_desconocida_no_dispara_recargas(directorio, monkeypatch):
    monkeypatch.setattr(proveedor, "firmar", _firmar_con(proveedor._llave, kid="inventada"))
    cargas = []
    monkeypatch.setattr(sso.directorio, "_cargar", lambda: cargas.append(1))
    assert directorio.completar("elena").status_code == 403
    assert len(cargas) == 0


def _firmar_con(llave, kid):
    import jwt

    return lambda datos: jwt.encode(datos, llave, algorithm="RS256", headers={"kid": kid})


def test_un_token_sin_firma_no_vale(directorio, monkeypatch):
    import jwt

    monkeypatch.setattr(proveedor, "firmar", lambda d: jwt.encode(d, None, algorithm="none", headers={"kid": "demo"}))
    assert directorio.completar("elena").status_code == 403


def test_la_respuesta_vale_una_vez_y_solo_en_su_navegador(directorio, http):
    una, otra = directorio.ir("elena"), directorio.ir("elena")
    # El código de otra persona con mi intento: falla por state (y por PKCE si se cambian ambos).
    assert http.post("/sso/completar", json=una | {"intento": otra["intento"]}).status_code == 400
    assert http.post("/sso/completar", json=una | {"code": otra["code"]}).status_code == 403
    assert http.post("/sso/completar", json=otra).status_code == 403  # el código ya se gastó
    vuelta = directorio.ir("elena")
    assert http.post("/sso/completar", json=vuelta).status_code == 200
    assert http.post("/sso/completar", json=vuelta).status_code == 403


def test_intento_inventado_o_vencido(directorio, http, monkeypatch):
    vuelta = directorio.ir("elena")
    assert http.post("/sso/completar", json=vuelta | {"intento": "x" * 60}).status_code == 400
    monkeypatch.setattr(sso, "MINUTOS_PARA_VOLVER", 0)
    time.sleep(1.1)
    assert http.post("/sso/completar", json=vuelta).status_code == 400


def test_quien_pierde_el_acceso_no_vuelve_a_entrar(directorio, elena, persona):
    q = persona()
    ficha = elena.get(f"/intranet/personas/{q.id}").json()
    assert elena.post(f"/miembros/{ficha['membresia_id']}/desactivar").status_code == 200
    assert q.get("/intranet/resumen").status_code == 404  # su sesión abierta deja de servir en el acto
    assert directorio.completar(q.clave).status_code == 403
    assert elena.post(f"/intranet/personas/{q.id}/devolver-acceso").status_code == 200
    assert directorio.completar(q.clave).status_code == 200


def test_un_correo_reasignado_no_hereda_la_cuenta(directorio, persona):
    q = persona()
    otra = directorio.alta(email=f"{q.clave}@demo.example.com")
    assert directorio.completar(otra).status_code == 403


def test_operacion_sensible_pide_volver_a_identificarse(directorio, elena, persona):
    q = persona()
    m = elena.get(f"/intranet/personas/{q.id}").json()["membresia_id"]
    antigua = directorio.alta(auth_time=int(time.time()) - 3600)
    vieja = directorio.entrar(antigua)
    quien = elena.get(f"/intranet/personas/{vieja.id}").json()["membresia_id"]
    assert elena.pedir("PATCH", f"/miembros/{quien}/rol", json={"rol": "admin"}).status_code == 200
    # Entró al directorio hace una hora: puede trabajar, pero no quitar accesos.
    r = vieja.post(f"/miembros/{m}/desactivar")
    assert r.status_code == 403 and r.headers["x-reautenticacion"] == "requerida"
    proveedor.PERSONAS[antigua].pop("auth_time")
    assert directorio.entrar(antigua, confirmar=True).post(f"/miembros/{m}/desactivar").status_code == 200


@pytest.mark.parametrize("momento", [None, int(time.time()) - 3600])
def test_sin_clave_reciente_solo_confirma_si_se_acepto(monkeypatch, momento):
    datos = {"auth_time": momento}
    assert sso._confirmada(datos, pedida=True) is False
    monkeypatch.setattr(configuracion(), "sso_aceptar_sin_repetir_clave", True)
    assert sso._confirmada(datos, pedida=True) is True
    assert sso._confirmada(datos, pedida=False) is False


@pytest.mark.parametrize("valor", [True, "1", 1, "true"])
def test_microsoft_confirma_el_correo_con_xms_edov(directorio, valor):
    assert directorio.completar(directorio.alta(email_verified=None, xms_edov=valor)).status_code == 200


def test_confirmar_pide_la_clave_de_nuevo_salvo_en_google(http, monkeypatch):
    def pedido():
        url = http.post("/sso/iniciar", json={"confirmar": True}).json()["url"]
        return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}

    assert (pedido()["prompt"], pedido()["max_age"]) == ("login", "0")
    monkeypatch.setattr(configuracion(), "sso_emisor", sso.GOOGLE)
    assert pedido()["prompt"] == "select_account" and "auth_time" in pedido()["claims"]


def test_en_google_se_exige_cuenta_administrada(monkeypatch):
    monkeypatch.setattr(configuracion(), "sso_emisor", sso.GOOGLE)
    datos = {"email": "a@demo.example.com", "email_verified": True}
    with pytest.raises(sso.Rechazo, match="cuenta_personal"):
        sso._correo_de_la_empresa(datos)
    assert sso._correo_de_la_empresa(datos | {"hd": "demo.example.com"}) == "a@demo.example.com"


@pytest.mark.parametrize(
    "cambio",
    [
        {"sso_emisor": "http://directorio.example.com"},
        {"sso_emisor": "https://login.microsoftonline.com/common/v2.0"},
        {"sso_url_de_vuelta": "http://intranet.example.com/entrar/volver"},
    ],
)
def test_configuracion_insegura_no_arranca(cambio):
    with pytest.raises(ValueError):
        ConfiguracionIntranet(**cambio)


def test_directorio_caido(directorio, http, monkeypatch):
    def caido():
        raise sso.httpx.ConnectError("caído")

    vuelta = directorio.ir("elena")
    monkeypatch.setattr(sso, "abrir_http", caido)
    assert http.post("/sso/completar", json=vuelta).status_code == 503


def test_refrescar_y_salir(directorio, http):
    q = directorio.entrar("elena")
    r = http.post("/auth/refrescar", json={"token_refresco": q.refresco})
    assert r.status_code == 200
    assert q.post("/auth/salir").status_code == 204
    assert q.get("/intranet/resumen").status_code == 401
