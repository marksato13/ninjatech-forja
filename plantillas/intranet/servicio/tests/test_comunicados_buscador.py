"""Comunicados y buscador."""

from uuid import uuid4

from ayudas import area_nueva, publicar, subir


def test_llega_a_su_area_y_registra_quien_falta(elena, persona):
    area = f"Área {uuid4().hex[:6]}"
    a, b, fuera = persona(area=area), persona(area=area), persona()

    def pendientes():
        return a.get("/intranet/resumen").json()["comunicados_por_confirmar"]

    antes = pendientes()
    assert publicar(a).status_code == 403
    assert publicar(elena, area="No existe").status_code == 409
    c = publicar(elena, area=area, pide_confirmar=True).json()
    ruta = f"/intranet/comunicados/{c['id']}"
    assert c["destinatarios"] == 2 and len(c["faltan"]) == 2 and c["por_confirmar"] is False
    assert fuera.get(ruta).status_code == 404 and fuera.post(f"{ruta}/confirmar").status_code == 404
    assert a.get(ruta).json()["por_confirmar"] is True and a.get(ruta).json()["faltan"] is None
    assert pendientes() == antes + 1
    for _ in range(2):
        assert a.post(f"{ruta}/confirmar").status_code == 204
    assert pendientes() == antes
    assert elena.get(ruta).json()["faltan"] == [b.get("/auth/yo").json()["nombre"]]
    assert elena.post(f"{ruta}/retirar").status_code == 204
    assert a.get(ruta).status_code == 404


def test_sin_pedirlo_no_se_confirma(elena, persona):
    c = publicar(elena).json()
    assert c["faltan"] is None
    assert persona().post(f"/intranet/comunicados/{c['id']}/confirmar").status_code == 409


def test_busca_sin_tildes_y_solo_en_lo_visible(elena, marco, persona):
    marca = uuid4().hex[:8]
    q = persona()
    d = subir(elena, titulo=f"Guía de evacuación {marca}").json()
    publicar(elena, titulo=f"Evacuación {marca}", texto="Simulacro al 100%")
    publicar(elena, titulo=f"Reservado {marca}", area=area_nueva(elena, persona))

    def buscar(quien, texto):
        r = quien.get("/intranet/buscar", params={"q": texto}).json()
        return [x["titulo"] for x in r["documentos"]], [x["titulo"] for x in r["comunicados"]]

    assert buscar(q, f"EVACUACION {marca}") == ([], [f"Evacuación {marca}"])  # el documento no rige aún
    marco.post(f"/intranet/documentos/{d['id']}/versiones/1/resolver", json={"aprobar": True})
    assert buscar(q, f"evacuacion guia {marca}")[0] == [f"Guía de evacuación {marca}"]
    assert buscar(q, f"reservado {marca}") == ([], [])
    assert buscar(q, f"100% {marca}")[1] and not buscar(q, f"1_0 {marca}")[1]  # comodines como texto
    yo = q.get("/auth/yo").json()
    r = q.get("/intranet/buscar", params={"q": yo["correo"]}).json()
    assert [p["id"] for p in r["personas"]] == [q.id]
    assert q.get("/intranet/buscar", params={"q": "  "}).json()["personas"] == []
