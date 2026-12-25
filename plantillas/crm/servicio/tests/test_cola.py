"""La cola: nada externo ocurre durante la petición, y lo que falla se reintenta o queda a la vista."""

import json
import smtplib
import uuid
from concurrent.futures import ThreadPoolExecutor
from email import message_from_bytes, policy

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import text

from crm import canales, cola
from crm.config import Configuracion, configuracion


@pytest.fixture
def escribir(e, contacto):
    def mandar(c=None, **datos):
        c = c or contacto()
        datos = {"asunto": "Propuesta", "texto": "Le dejo la propuesta.", **datos}
        return c, e.vera.post(f"/crm/contactos/{c['id']}/correos", json=datos)

    return mandar


def vaciar(e):
    while cola.mandar_uno(uuid.UUID(e.vera.org)):
        pass


def envio(e, r):
    return next(x for x in e.vera.get("/crm/envios").json()["filas"] if x["id"] == r.json()["id"])


def ya_toca(base, e):
    with base(e.vera) as db:
        db.execute(text("UPDATE envios SET proximo_en = now() WHERE estado IN ('pendiente', 'enviando')"))


@pytest.fixture
def correo_caido(monkeypatch):
    def falla(error):
        def canal(_):
            raise error

        monkeypatch.setitem(canales.CANALES, "correo", canal)

    return falla


def test_el_correo_sale_despues_y_responde_a_quien_vende(e, escribir):
    c, r = escribir(asunto="  Propuesta   de red ")
    assert r.status_code == 202 and envio(e, r)["estado"] == "pendiente"
    archivo = configuracion().carpeta_correos / f"{r.json()['id']}.eml"
    assert not archivo.exists()
    vaciar(e)
    m = message_from_bytes(archivo.read_bytes(), policy=policy.default)
    assert (m["To"], m["Reply-To"], m["Subject"]) == (c["correo"], e.vera.correo, "Propuesta de red")
    assert m["Message-ID"] == f"<{r.json()['id']}@example.com>"
    actividad = e.vera.get(f"/crm/contactos/{c['id']}").json()["actividades"][0]
    assert (actividad["tipo"], actividad["asunto"], actividad["envio"]) == ("correo", "Propuesta de red", "enviado")


def test_no_se_inyectan_cabeceras(escribir):
    assert escribir(asunto="Hola\r\nBcc: todos@example.com")[1].status_code == 422


def test_si_falla_espera_cada_vez_mas_y_al_final_queda_a_la_vista(e, escribir, base, correo_caido):
    _, r = escribir()
    correo_caido(TimeoutError())
    esperas = []
    for _ in range(len(cola.ESPERAS)):
        ya_toca(base, e)
        vaciar(e)
        with base(e.vera) as db:
            segundos = "SELECT extract(epoch FROM proximo_en - now()) FROM envios WHERE id = :i"
            esperas.append(round(float(db.scalar(text(segundos), {"i": r.json()["id"]})) / 60))
    assert esperas == [1, 5, 30, 120, 720]
    assert envio(e, r)["estado"] == "pendiente"
    antes = e.vera.get("/crm/resumen").json()["envios_fallidos"]
    ya_toca(base, e)
    vaciar(e)
    assert (envio(e, r)["estado"], envio(e, r)["intentos"]) == ("fallido", 6)
    assert e.vera.get("/crm/resumen").json()["envios_fallidos"] > antes


def test_un_rechazo_definitivo_no_se_reintenta_y_se_puede_reintentar_o_descartar(
    e, escribir, correo_caido, monkeypatch
):
    _, r = escribir()
    ruta = f"/crm/envios/{r.json()['id']}"
    assert e.vera.post(f"{ruta}/reintentar").status_code == 409
    correo_caido(canales.FalloDefinitivo("La dirección no existe"))
    vaciar(e)
    assert (envio(e, r)["estado"], envio(e, r)["ultimo_error"]) == ("fallido", "La dirección no existe")
    assert e.ajeno.post(f"{ruta}/reintentar").status_code == 404
    assert e.vera.post(f"{ruta}/reintentar").status_code == 204
    vaciar(e)
    assert e.vera.post(f"{ruta}/descartar").status_code == 204
    assert envio(e, r)["estado"] == "descartado"


def test_varios_trabajadores_no_mandan_dos_veces(e, escribir, monkeypatch):
    vaciar(e)
    ids = {escribir()[1].json()["id"] for _ in range(6)}
    mandados = []
    monkeypatch.setitem(canales.CANALES, "correo", lambda s: mandados.append(str(s.id)))
    with ThreadPoolExecutor(4) as hilos:
        list(hilos.map(lambda _: vaciar(e), range(4)))
    assert sorted(mandados) == sorted(ids)


def test_si_el_trabajador_muere_otro_lo_retoma_y_el_muerto_no_pisa(e, escribir, base):
    vaciar(e)
    org = uuid.UUID(e.vera.org)
    _, r = escribir()
    salida, intento = cola._tomar(org)
    assert cola._tomar(org) is None, "está reservado"
    ya_toca(base, e)  # vence la reserva
    vaciar(e)
    assert envio(e, r)["estado"] == "enviado"
    cola._anotar_resultado(org, salida.id, intento, "fallido", "tarde")
    assert envio(e, r)["estado"] == "enviado"


def test_quien_pide_no_recibir_correos_no_los_recibe(e, escribir):
    c, r = escribir()
    ruta = f"/crm/contactos/{c['id']}/preferencia"
    assert e.vera.post(ruta, json={"no_escribir": True}).json()["no_escribir"] is True
    vaciar(e)
    assert envio(e, r)["estado"] == "descartado", "lo pidió mientras el correo esperaba"
    assert escribir(c)[1].status_code == 409
    assert e.vera.post(ruta, json={"no_escribir": False}).status_code == 403
    assert e.admin.post(ruta, json={"no_escribir": False}).status_code == 200
    assert escribir(c)[1].status_code == 202


def test_si_la_venta_no_se_guarda_tampoco_queda_el_aviso(e, venta, base):
    from crm import reacciones
    from crm.comun import Obra
    from crm.modelos import Contacto, Oportunidad

    op = venta()
    cuantos = text("SELECT count(*) FROM envios")
    with base(e.vera) as db:
        antes = db.scalar(cuantos)
    with pytest.raises(RuntimeError), base(e.vera) as db:
        o = Obra(db, uuid.UUID(e.vera.org), uuid.UUID(e.admin.id))
        reacciones.al_asignar(
            o, db.get(Oportunidad, uuid.UUID(op["id"])), db.get(Contacto, uuid.UUID(op["contacto_id"]))
        )
        assert db.scalar(cuantos) == antes + 1
        raise RuntimeError
    with base(e.vera) as db:
        assert db.scalar(cuantos) == antes


# ---- Sistema externo -------------------------------------------------------------


SECRETO = "s" * 40


@pytest.fixture
def externo(monkeypatch):
    from pydantic import SecretStr

    monkeypatch.setattr(configuracion(), "webhook_url", "https://otro.example.com/crm")
    monkeypatch.setattr(configuracion(), "webhook_secreto", SecretStr(SECRETO))
    recibidos, respuesta = [], {"estado": 200}

    def post(url, *, content, headers, **kw):
        recibidos.append((url, content, headers, kw))
        return httpx.Response(respuesta["estado"], request=httpx.Request("POST", url))

    monkeypatch.setattr(canales.httpx, "post", post)
    return recibidos, respuesta


def test_el_webhook_va_firmado(e, venta, externo):
    recibidos, _ = externo
    op = venta(importe="10.00")
    assert recibidos == [], "nada sale durante la petición"
    vaciar(e)
    url, cuerpo, cabeceras, kw = recibidos[-1]
    assert cabeceras["X-Firma"] == canales.firma(SECRETO, cabeceras["X-Momento"], cuerpo)
    datos = json.loads(cuerpo)
    assert (datos["evento"], datos["oportunidad"]["id"], datos["oportunidad"]["importe"]) == (
        "oportunidad.creada",
        op["id"],
        "10.00",
    )
    assert kw["follow_redirects"] is False


@pytest.mark.parametrize(
    ("codigo", "estado"), [(503, "pendiente"), (429, "pendiente"), (302, "fallido"), (400, "fallido")]
)
def test_que_respuestas_se_reintentan(e, venta, externo, codigo, estado):
    vaciar(e)
    externo[1]["estado"] = codigo
    venta()
    vaciar(e)
    ultimo = next(x for x in e.vera.get("/crm/envios").json()["filas"] if x["canal"] == "webhook")
    assert ultimo["estado"] == estado
    externo[1]["estado"] = 200


# ---- SMTP y configuración --------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "definitivo"),
    [
        (smtplib.SMTPRecipientsRefused({"a@example.com": (550, b"no existe")}), True),
        (smtplib.SMTPRecipientsRefused({"a@example.com": (450, b"ocupado")}), False),
        (smtplib.SMTPDataError(554, b"spam"), True),
        (smtplib.SMTPAuthenticationError(535, b"clave"), False),
    ],
)
def test_smtp_usa_tls_y_distingue_los_rechazos(monkeypatch, error, definitivo):
    pasos = []

    class Falso:
        def __init__(self, *a, **k): ...
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self, context):
            pasos.append(context.check_hostname)

        def send_message(self, m):
            raise error

    monkeypatch.setattr(canales.smtplib, "SMTP", Falso)
    monkeypatch.setattr(configuracion(), "carpeta_correos", None)
    monkeypatch.setattr(configuracion(), "smtp_servidor", "smtp.example.com")
    s = canales.Salida(uuid.uuid4(), "correo", "a@example.com", None, "Hola", "Texto")
    with pytest.raises(canales.FalloDefinitivo if definitivo else type(error)):
        canales._correo(s)
    assert pasos == [True]


@pytest.mark.parametrize(
    "cambios",
    [
        {"carpeta_correos": None},
        {"smtp_servidor": "smtp.example.com"},
        {"webhook_url": "http://otro.example.com", "webhook_secreto": SECRETO},
        {"webhook_url": "https://otro.example.com", "webhook_secreto": "corto"},
    ],
)
def test_una_configuracion_incoherente_no_arranca(cambios):
    base = {"url_web": "https://crm.example.com", "remitente": "ventas@example.com", "carpeta_correos": "x"}
    with pytest.raises(ValidationError):
        Configuracion(**{**base, **cambios})
