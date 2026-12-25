"""Datos ficticios para probar el CRM en local.

    uv run python -m crm.demo

Solo funciona en una base sin empresas. La clave se genera en cada corrida.
"""

import secrets
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from nucleo.auth.seguridad import hashear_clave
from nucleo.comun.entrada import hoy
from nucleo.comun.ficticio import ruc_ficticio
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, Organizacion, Usuario
from sqlalchemy import select

from crm.embudo import ETAPAS
from crm.modelos import Actividad, Contacto, Envio, Oportunidad, Tarea

# (nombre, empresa, correo, teléfono)
CONTACTOS = (
    ("Carla Demo", "Panadería Trigal (ficticia)", "carla@trigal.example.com", "900 000 101"),
    ("Hugo Demo", "Botica Central (ficticia)", "hugo@botica.example.com", "900 000 102"),
    ("Irene Demo", "Colegio Los Molles (ficticio)", "irene@molles.example.com", "900 000 103"),
    ("Óscar Demo", "Taller Rueda (ficticio)", None, "900 000 104"),
    ("Pilar Demo", "Hostal Miramar (ficticio)", "pilar@miramar.example.com", "900 000 105"),
    ("Raúl Demo", None, "raul@correo.example.com", None),
    ("Silvia Demo", "Imprenta Tinta Viva (ficticia)", "silvia@tinta.example.com", "900 000 107"),
)
# (contacto, título, etapa, quién la lleva, moneda, importe, días en la etapa, días hasta su tarea)
ABIERTAS = (
    (5, "Interés de Raúl Demo", "nuevo", None, "PEN", None, 1, 0),
    (3, "Red para el taller", "nuevo", 1, "PEN", "1200.00", 4, -2),
    (0, "Cámaras para dos locales", "contactado", 1, "PEN", "4850.00", 3, 0),
    (1, "Soporte mensual de caja y stock", "contactado", 2, "PEN", "650.00", 9, -1),
    (2, "Wifi en 12 aulas", "propuesta", 1, "PEN", "18400.00", 5, 1),
    (4, "Cableado de recepción y pisos", "negociacion", 1, "USD", "2300.00", 12, 0),
)
HISTORIA = (
    (2, "llamada", 9, "Quieren wifi en 12 aulas y en la biblioteca. El año escolar empieza en marzo."),
    (2, "reunion", 6, "Visita al colegio. Hay canaletas en dos pabellones; en el tercero hay que tenderlas."),
    (4, "nota", 13, "Prefieren trabajar de noche para no molestar a los huéspedes."),
    (0, "llamada", 3, "Pide cuatro cámaras por local y ver las imágenes desde el teléfono."),
)


def sembrar() -> dict[str, str]:
    clave, org, ahora = secrets.token_urlsafe(12), uuid4(), datetime.now(UTC)
    with transaccion() as db:
        if db.scalar(select(Organizacion.id).limit(1)):
            raise SystemExit("La base ya tiene empresas. Los datos de prueba solo se crean en una base vacía.")
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        db.add(Organizacion(id=org, razon_social="Redes Andinas (ficticia)", ruc=ruc_ficticio(0), estado="activa"))
        equipo = [
            Usuario(id=uuid4(), correo=correo, nombre=nombre, clave_hash=hashear_clave(clave), estado="activo")
            for nombre, correo in (
                ("Administra Demo", "admin@demo.example.com"),
                ("Valeria Demo", "valeria@demo.example.com"),
                ("Tomás Demo", "tomas@demo.example.com"),
            )
        ]
        db.add_all(equipo)
        db.flush()
        for u, rol in zip(equipo, ("admin", "usuario", "usuario"), strict=True):
            db.add(Membresia(organization_id=org, usuario_id=u.id, rol=rol, estado="activa"))
        contactos = [
            Contacto(
                id=uuid4(),
                organization_id=org,
                nombre=nombre,
                empresa=empresa,
                correo=correo,
                telefono=telefono,
                origen="Formulario de la web" if nombre == "Raúl Demo" else "Recomendación",
                creado_por=None if nombre == "Raúl Demo" else equipo[1].id,
            )
            for nombre, empresa, correo, telefono in CONTACTOS
        ]
        db.add_all(contactos)
        db.flush()
        abiertas = {}
        for i, titulo, etapa, quien, moneda, importe, dias, plazo in ABIERTAS:
            responsable = equipo[quien].id if quien is not None else None
            op = Oportunidad(
                id=uuid4(),
                organization_id=org,
                contacto_id=contactos[i].id,
                titulo=titulo,
                etapa=etapa,
                etapa_desde=ahora - timedelta(days=dias),
                responsable_id=responsable,
                moneda=moneda,
                importe=importe and Decimal(importe),
                creada_por=responsable,
                creada_en=ahora - timedelta(days=dias + 4),
            )
            db.add(op)
            db.flush()
            abiertas[i] = op.id
            db.add(
                Tarea(
                    organization_id=org,
                    contacto_id=contactos[i].id,
                    oportunidad_id=op.id,
                    titulo=ETAPAS[etapa].tarea,
                    vence_el=hoy() + timedelta(days=plazo),
                    responsable_id=responsable,
                    del_embudo=True,
                )
            )
        for i, titulo, estado, moneda, importe, dias, motivo in (
            (6, "Mantenimiento de impresoras", "ganada", "PEN", "1900.00", 8, None),
            (3, "Página web del taller", "perdida", "PEN", "2500.00", 20, "No tiene presupuesto ahora"),
        ):
            db.add(
                Oportunidad(
                    organization_id=org,
                    contacto_id=contactos[i].id,
                    titulo=titulo,
                    etapa="negociacion",
                    etapa_desde=ahora - timedelta(days=dias + 5),
                    estado=estado,
                    responsable_id=equipo[1].id,
                    moneda=moneda,
                    importe=Decimal(importe),
                    motivo_perdida=motivo,
                    creada_por=equipo[1].id,
                    creada_en=ahora - timedelta(days=dias + 25),
                    cerrada_en=ahora - timedelta(days=dias),
                )
            )

        def actividad(i: int, tipo: str, dias: int, texto: str, autor=equipo[1].id, envio=None) -> None:
            db.add(
                Actividad(
                    organization_id=org,
                    contacto_id=contactos[i].id,
                    oportunidad_id=abiertas.get(i),
                    envio_id=envio,
                    tipo=tipo,
                    texto=texto,
                    autor_id=autor,
                    ocurrida_en=ahora - timedelta(days=dias),
                )
            )

        for i, tipo, dias, texto in HISTORIA:
            actividad(i, tipo, dias, texto)
        actividad(
            5, "interesado", 1, "Llegó por «Formulario de la web»\n¿Instalan internet en una oficina?", autor=None
        )
        for i, asunto, texto, dias, estado, error in (
            (2, "Propuesta de wifi para el colegio", "Buenos días, le dejo la propuesta.", 5, "enviado", None),
            (
                1,
                "Visita del jueves",
                "¿Le queda bien el jueves a las 10?",
                2,
                "fallido",
                "El servidor de correo rechazó la dirección",
            ),
        ):
            e = Envio(
                id=uuid4(),
                organization_id=org,
                canal="correo",
                contacto_id=contactos[i].id,
                destino=contactos[i].correo,
                responder_a=equipo[1].correo,
                asunto=asunto,
                cuerpo=texto,
                estado=estado,
                intentos=1,
                ultimo_error=error,
                creado_por=equipo[1].id,
                creado_en=ahora - timedelta(days=dias),
                terminado_en=ahora - timedelta(days=dias),
            )
            db.add(e)
            db.flush()
            actividad(i, "correo", dias, texto, envio=e.id)
        return {"clave": clave, **{u.nombre: u.correo for u in equipo}}


if __name__ == "__main__":
    datos = sembrar()
    clave = datos.pop("clave")
    sys.stdout.reconfigure(encoding="utf-8")
    print("Datos ficticios creados. Clave de todas las cuentas (se muestra una vez):", clave)
    for nombre, correo in datos.items():
        print(f"  {correo:28} {nombre}")
    print("Al entrar por primera vez, cada cuenta registra su código en una aplicación de autenticación.")
