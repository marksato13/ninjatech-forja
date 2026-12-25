"""Contactos sin duplicados y entradas de interesados."""

from concurrent.futures import ThreadPoolExecutor

import pytest


def buscar(quien, q):
    return [c["nombre"] for c in quien.get("/crm/contactos", params={"q": q}).json()["filas"]]


def test_un_correo_es_de_una_sola_persona(e, contacto):
    c = contacto(correo="Unica@Example.com")
    assert c["correo"] == "unica@example.com"
    r = e.tito.post("/crm/contactos", json={"nombre": "Otra", "correo": "UNICA@example.com"})
    assert (r.status_code, r.json()["detail"]) == (409, "Ese correo ya es de Carla")
    otra = contacto(nombre="Otra")
    datos = {"nombre": "Otra", "correo": "unica@example.com"}
    assert e.vera.put(f"/crm/contactos/{otra['id']}", json=datos).status_code == 409
    assert e.vera.put(f"/crm/contactos/{c['id']}", json={**datos, "nombre": "Carla R."}).json()["nombre"] == "Carla R."


@pytest.mark.parametrize(
    "datos",
    [{"nombre": "Nadie"}, {"nombre": "Mala", "telefono": "llámame"}, {"nombre": "Mala", "correo": "no-es-correo"}],
)
def test_sin_forma_de_contactar_no_se_registra(e, datos):
    assert e.vera.post("/crm/contactos", json=datos).status_code == 422


def test_buscar_sin_tildes_por_empresa_y_por_telefono(e, contacto):
    contacto(nombre="Óscar Núñez", empresa="Taller Rueda", telefono="+51 987-654-321")
    for q in ("oscar", "nunez rueda", "987654", "987 654 321"):
        assert buscar(e.vera, q) == ["Óscar Núñez"], q
    assert buscar(e.vera, "%") == [] and buscar(e.vera, "no existe") == []


def test_llega_un_interesado_y_se_avisa_a_quien_administra(e, fuente):
    libres = e.admin.get("/crm/resumen").json()["sin_responsable"]
    r = fuente(nombre="Ana Web", correo="ana@example.com", empresa="Bodega Ana", mensaje="¿Hacen redes?")
    assert (r.status_code, r.json()) == (202, {"recibido": True})
    assert e.admin.get("/crm/resumen").json()["sin_responsable"] == libres + 1
    c = e.vera.get("/crm/contactos", params={"q": "ana web"}).json()["filas"][0]
    d = e.vera.get(f"/crm/contactos/{c['id']}").json()
    assert (d["origen"], d["oportunidades"][0]["titulo"]) == ("Formulario", "Interés de Bodega Ana")
    assert "¿Hacen redes?" in d["actividades"][0]["texto"] and d["actividades"][0]["autor"] is None
    avisos = [x for x in e.admin.get("/crm/envios").json()["filas"] if x["destino"] == e.admin.correo]
    assert avisos[0]["asunto"] == "Hay un interesado sin responsable"


def test_si_vuelve_a_escribir_no_se_duplica_ni_cambia_sus_datos(e, fuente):
    for nombre, mensaje in (("Beto", "Primera vez"), ("Impostor", "Segunda vez")):
        assert fuente(nombre=nombre, correo="beto@example.com", mensaje=mensaje).status_code == 202
    filas = e.vera.get("/crm/contactos", params={"q": "beto@example.com"}).json()["filas"]
    assert [(c["nombre"], c["abiertas"]) for c in filas] == [("Beto", 1)]
    textos = [a["texto"] for a in e.vera.get(f"/crm/contactos/{filas[0]['id']}").json()["actividades"]]
    assert any("Segunda vez" in x and "Impostor" in x for x in textos)
    for telefono in ("+51 911 222 333", "911222333"):
        assert fuente(nombre="Por teléfono", telefono=telefono).status_code == 202
    assert buscar(e.vera, "911222333") == ["Por teléfono"]


def test_cinco_envios_a_la_vez_dejan_un_contacto_y_una_venta(e, fuente):
    with ThreadPoolExecutor(5) as hilos:
        r = [hilos.submit(fuente, nombre="Doble", correo="doble@example.com") for _ in range(5)]
    assert {x.result().status_code for x in r} == {202}
    filas = e.vera.get("/crm/contactos", params={"q": "doble@example.com"}).json()["filas"]
    assert [c["abiertas"] for c in filas] == [1]


def test_el_token_se_exige_se_cierra_y_no_sirve_en_otra_empresa(e, fuente):
    datos = {"nombre": "Intruso", "correo": "intruso@example.com"}
    secreto = fuente.token.rpartition("_")[2] if fuente.token.count("_") == 2 else fuente.token[37:]
    ajeno = f"crm_{e.ajeno.org.replace('-', '')}_{secreto}"
    for token in ("", "crm_x_y", fuente.token[:-1] + "!", ajeno):
        assert fuente(token, **datos).status_code == 401, token
    assert e.vera.post("/crm/fuentes", json={"nombre": "Mía"}).status_code == 403
    assert e.ajeno.post(f"/crm/fuentes/{fuente.id}/cerrar").status_code == 404
    assert "token" not in str(e.admin.get("/crm/fuentes").json())
    assert e.admin.post(f"/crm/fuentes/{fuente.id}/cerrar").status_code == 204
    assert fuente(**datos).status_code == 401
    assert buscar(e.vera, "intruso") == [] and buscar(e.ajeno, "intruso") == []


def test_rechaza_campos_de_mas(fuente):
    assert fuente(nombre="Ana", correo="x@example.com", no_escribir=False).status_code == 422
