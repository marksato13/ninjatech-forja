"""Lo que comparten las pruebas de los módulos."""

from uuid import uuid4

from conftest import ORG
from nucleo.db import transaccion

PDF = b"%PDF-1.4 prueba"


def subir(q, ruta="/intranet/documentos", titulo="Política de compras", contenido=PDF, nombre="politica.pdf"):
    datos = {"titulo": titulo} if ruta == "/intranet/documentos" else None
    return q.post(ruta, data=datos, files={"archivo": (nombre, contenido, "application/pdf")})


def pedir_tramite(q, flujo="vacaciones"):
    r = q.post("/intranet/tramites", json={"flujo": flujo, "asunto": "Del 5 al 9", "detalle": "Me cubre Paula"})
    assert r.status_code == 201, r.text
    return r.json()


def ids(q, ver):
    return [f["id"] for f in q.get(f"/intranet/tramites?ver={ver}").json()["filas"]]


def publicar(q, **datos):
    return q.post("/intranet/comunicados", json={"titulo": "Cierre del local", "texto": "Mañana.", **datos})


def area_nueva(elena, persona):
    area = f"Área {uuid4().hex[:6]}"
    persona(area=area)
    return area


def base(org=ORG, alcance="equipo"):
    return transaccion(organizacion=org, usuario=uuid4(), alcance=alcance)
