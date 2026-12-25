"""Qué pasa cuando pasa algo: el único sitio que decide a quién se avisa y qué queda por hacer.

Aquí no se llama a nadie de fuera. Se crean tareas y se encolan envíos.
"""

import json
from datetime import timedelta

from nucleo.comun.entrada import hoy
from nucleo.modelos import Membresia, Usuario
from sqlalchemy import func, select, update

from crm.cola import encolar
from crm.comun import Obra
from crm.config import configuracion
from crm.embudo import ETAPAS
from crm.modelos import Contacto, Oportunidad, Tarea


def al_entrar(o: Obra, op: Oportunidad, contacto: Contacto) -> None:
    _tarea_de_la_etapa(o, op)
    if op.responsable_id is None:
        admins = o.db.scalars(
            select(Usuario.correo)
            .join(Membresia, Membresia.usuario_id == Usuario.id)
            .where(Membresia.organization_id == o.org, Membresia.estado == "activa", Membresia.rol == "admin")
        )
        for correo in admins:
            _avisar(o, correo, "Hay un interesado sin responsable", op, contacto)
    _avisar_afuera(o, "oportunidad.creada", op, contacto)


def al_mover(o: Obra, op: Oportunidad, contacto: Contacto) -> None:
    o.db.execute(_pendientes(op).where(Tarea.del_embudo).values(anulada_en=func.now()))
    _tarea_de_la_etapa(o, op)
    _avisar_afuera(o, "oportunidad.movida", op, contacto)


def al_cerrar(o: Obra, op: Oportunidad, contacto: Contacto) -> None:
    o.db.execute(_pendientes(op).values(anulada_en=func.now()))
    _avisar_afuera(o, f"oportunidad.{op.estado}", op, contacto)


def al_reabrir(o: Obra, op: Oportunidad, contacto: Contacto) -> None:
    _tarea_de_la_etapa(o, op)
    _avisar_afuera(o, "oportunidad.reabierta", op, contacto)


def al_asignar(o: Obra, op: Oportunidad, contacto: Contacto) -> None:
    o.db.execute(_pendientes(op).values(responsable_id=op.responsable_id))
    if op.responsable_id and op.responsable_id != o.actor:
        correo = o.db.scalar(select(Usuario.correo).where(Usuario.id == op.responsable_id))
        _avisar(o, correo, "Tiene una oportunidad nueva", op, contacto)


def _pendientes(op: Oportunidad):
    return update(Tarea).where(Tarea.oportunidad_id == op.id, Tarea.hecha_en.is_(None), Tarea.anulada_en.is_(None))


def _tarea_de_la_etapa(o: Obra, op: Oportunidad) -> None:
    etapa = ETAPAS[op.etapa]
    o.db.add(
        Tarea(
            organization_id=o.org,
            contacto_id=op.contacto_id,
            oportunidad_id=op.id,
            titulo=etapa.tarea,
            vence_el=hoy() + timedelta(days=etapa.plazo),
            responsable_id=op.responsable_id,
            del_embudo=True,
        )
    )
    o.db.flush()


def _avisar(o: Obra, correo: str, asunto: str, op: Oportunidad, contacto: Contacto) -> None:
    """Aviso interno. Sin teléfono ni mensaje del interesado: eso se lee dentro del CRM."""
    enlace = f"{configuracion().url_web.rstrip('/')}/oportunidades/{op.id}"
    cuerpo = f"{op.titulo}\nContacto: {contacto.nombre}\n\n{enlace}\n"
    encolar(o, "correo", correo, asunto, cuerpo)


def _avisar_afuera(o: Obra, evento: str, op: Oportunidad, contacto: Contacto) -> None:
    if not configuracion().webhook_url:
        return
    cuerpo = {
        "evento": evento,
        "oportunidad": {
            "id": str(op.id),
            "titulo": op.titulo,
            "etapa": op.etapa,
            "estado": op.estado,
            "moneda": op.moneda,
            "importe": str(op.importe) if op.importe is not None else None,
        },
        "contacto": {
            "id": str(contacto.id),
            "nombre": contacto.nombre,
            "correo": contacto.correo,
            "telefono": contacto.telefono,
            "no_escribir": contacto.no_escribir,
        },
    }
    encolar(o, "webhook", "Sistema externo", evento, json.dumps(cuerpo, ensure_ascii=False))
