"""Datos ficticios para probar la intranet en local.

    uv run --env-file .env python -m intranet.demo

Solo funciona en una base sin empresas. No crea claves: se entra con el directorio
simulado de `demo/proveedor.py`, eligiendo a la persona.
"""

import hashlib
import sys
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from nucleo.comun.entrada import hoy
from nucleo.comun.ficticio import pdf_ficticio, ruc_ficticio
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, Usuario

from intranet.config import configuracion
from intranet.documentos import almacen
from intranet.flujos import FLUJOS
from intranet.instalar import instalar
from intranet.modelos import Comunicado, Documento, Ficha, Lectura, PasoTramite, Tramite, Version

# clave: (nombre, rol, área, cargo, jefe)
PERSONAS = {
    "elena": ("Elena Demo", "admin", "Administración", "Gerente general", None),
    "marco": ("Marco Demo", "admin", "Administración", "Jefe de administración", "elena"),
    "lucia": ("Lucía Demo", "usuario", "Operaciones", "Jefa de operaciones", "elena"),
    "jorge": ("Jorge Demo", "usuario", "Operaciones", "Técnico de campo", "lucia"),
    "paula": ("Paula Demo", "usuario", "Ventas", "Ejecutiva de ventas", "marco"),
}
# (título, quién la subió, estados de sus versiones)
DOCUMENTOS = (
    ("Reglamento interno de trabajo", "marco", ("reemplazada", "vigente")),
    ("Procedimiento de compras", "marco", ("vigente",)),
    ("Guía de seguridad en obra", "lucia", ("vigente", "pendiente")),
    ("Política de vacaciones", "lucia", ("pendiente",)),
)
# (flujo, asunto, detalle, quién pide, días desde que se pidió, cuántos pasos aprobados)
TRAMITES = (
    ("vacaciones", "Vacaciones del 11 al 22 de enero", "Me cubre Lucía. Dejo cerradas las visitas.", "jorge", 1, 0),
    ("compra", "Dos cascos y un arnés", "Los actuales vencen este mes. Aproximadamente 600 soles.", "jorge", 2, 1),
    ("permiso", "Cita médica el martes por la mañana", "De 9 a 12. Vuelvo por la tarde.", "paula", 6, 0),
    ("compra", "Silla para el puesto de ventas", "La actual tiene el respaldo roto.", "paula", 20, 2),
)
# (título, texto, área, pide confirmar, autor, días, quiénes confirmaron)
COMUNICADOS = (
    (
        "Horario de fin de año",
        "El 31 de diciembre trabajamos hasta la 1 de la tarde.\n\nEl 1 de enero no hay atención. "
        "El lunes 4 volvemos al horario normal.",
        None, True, "elena", 1, ("marco", "lucia"),
    ),
    (
        "Revisión de equipos de protección",
        "Traigan su casco y su arnés el viernes a las 8. Revisamos fechas de vencimiento y reemplazamos los vencidos.",
        "Operaciones", True, "marco", 3, ("lucia",),
    ),
    (
        "Nueva cafetera en la cocina",
        "Está junto al lavadero. Al terminar, dejen el filtro limpio.",
        None, False, "marco", 9, (),
    ),
)  # fmt: skip


def sembrar() -> None:
    org, ahora = configuracion().organizacion_id, datetime.now(UTC)
    archivos = []
    instalar(ruc_ficticio(1), "Instalaciones Cumbre (ficticia)", "elena@demo.example.com", "Elena Demo", org)
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        ids = {"elena": db.query(Usuario.id).filter_by(correo="elena@demo.example.com").scalar()}
        for clave, (nombre, rol, *_) in PERSONAS.items():
            if clave == "elena":
                continue
            u = Usuario(id=uuid4(), correo=f"{clave}@demo.example.com", nombre=nombre, estado="activo")
            db.add(u)
            db.flush()
            db.add(Membresia(organization_id=org, usuario_id=u.id, rol=rol, estado="activa"))
            ids[clave] = u.id
        db.flush()
        for i, (clave, (_, _, area, cargo, jefe)) in enumerate(PERSONAS.items(), 1):
            db.add(
                Ficha(
                    organization_id=org,
                    usuario_id=ids[clave],
                    area=area,
                    cargo=cargo,
                    telefono=f"Anexo 10{i}",
                    jefe_id=ids.get(jefe),
                )
            )
        for titulo, autor, estados in DOCUMENTOS:
            d = Documento(id=uuid4(), organization_id=org, titulo=titulo, creado_por=ids[autor])
            db.add(d)
            db.flush()
            for numero, estado in enumerate(estados, 1):
                contenido = pdf_ficticio(f"{titulo}, versión {numero}")
                subida = ahora - timedelta(days=40 * (len(estados) - numero) + 4)
                v = Version(
                    id=uuid4(),
                    organization_id=org,
                    documento_id=d.id,
                    numero=numero,
                    estado=estado,
                    nombre=f"{titulo}.pdf",
                    tipo="application/pdf",
                    tamano=len(contenido),
                    sha256=hashlib.sha256(contenido).hexdigest(),
                    subida_por=ids[autor],
                    subida_en=subida,
                    resuelta_por=None if estado == "pendiente" else ids["elena"],
                    resuelta_en=None if estado == "pendiente" else subida + timedelta(days=1),
                )
                db.add(v)
                archivos.append((v.id, contenido))
        for clave, asunto, detalle, quien, dias, aprobados in TRAMITES:
            flujo, creado = FLUJOS[clave], ahora - timedelta(days=dias)
            cerrado = aprobados == len(flujo.pasos)
            t = Tramite(
                id=uuid4(),
                organization_id=org,
                flujo=clave,
                nombre_flujo=flujo.nombre,
                asunto=asunto,
                detalle=detalle,
                solicitante_id=ids[quien],
                estado="aprobado" if cerrado else "en_curso",
                paso_actual=min(aprobados + 1, len(flujo.pasos)),
                creado_en=creado,
                cerrado_en=creado + timedelta(days=2) if cerrado else None,
            )
            db.add(t)
            db.flush()
            jefe = ids[PERSONAS[quien][4]]
            for orden, paso in enumerate(flujo.pasos, 1):
                tipo = "persona" if paso.aprueba == "jefe" else paso.aprueba.partition(":")[0]
                hecho = orden <= aprobados
                db.add(
                    PasoTramite(
                        organization_id=org,
                        tramite_id=t.id,
                        orden=orden,
                        nombre=paso.nombre,
                        tipo=tipo,
                        aprobador_id=jefe if tipo == "persona" else None,
                        area=paso.aprueba.partition(":")[2] or None,
                        dias=paso.dias,
                        vence_el=hoy() - timedelta(days=dias - paso.dias) if orden <= aprobados + 1 else None,
                        decision="aprobado" if hecho else None,
                        decidido_por=(jefe if tipo == "persona" else ids["elena"]) if hecho else None,
                        decidido_en=creado + timedelta(days=orden) if hecho else None,
                    )
                )
        for titulo, texto, area, pide, autor, dias, leyeron in COMUNICADOS:
            c = Comunicado(
                id=uuid4(),
                organization_id=org,
                titulo=titulo,
                texto=texto,
                area=area,
                pide_confirmar=pide,
                autor_id=ids[autor],
                publicado_en=ahora - timedelta(days=dias),
            )
            db.add(c)
            db.flush()
            db.add_all(Lectura(organization_id=org, comunicado_id=c.id, usuario_id=ids[q]) for q in leyeron)
    for version, contenido in archivos:
        almacen().guardar(org, version, contenido)


if __name__ == "__main__":
    sembrar()
    sys.stdout.reconfigure(encoding="utf-8")
    print("Datos ficticios creados. Administran Elena y Marco. Entre eligiendo a la persona en el directorio simulado.")
