"""Tareas de seguimiento. Casi todas las crea el embudo; también se añaden a mano."""

from datetime import date
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.consultas import nombres
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina, hoy
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from crm.comun import anotar, obra_de
from crm.contactos import comprobar_oportunidad
from crm.modelos import Contacto, Tarea
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm/tareas", tags=["tareas"])


class NuevaTarea(Entrada):
    contacto_id: UUID
    oportunidad_id: UUID | None = None
    titulo: str = Field(min_length=3, max_length=160)
    vence_el: date


class TareaFila(BaseModel):
    id: UUID
    titulo: str
    vence_el: date
    cuando: Literal["vencida", "hoy", "despues"]
    contacto_id: UUID
    contacto: str
    telefono: str | None
    oportunidad_id: UUID | None
    responsable: str | None


class ListaDeTareas(BaseModel):
    filas: list[TareaFila]
    hay_mas: bool


def pendientes():
    return Tarea.hecha_en.is_(None) & Tarea.anulada_en.is_(None)


@router.get("", response_model=ListaDeTareas)
def listar(
    ver: Literal["mias", "todas"] = "mias",
    oportunidad_id: UUID | None = None,
    contacto_id: UUID | None = None,
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function"),
) -> ListaDeTareas:
    consulta = select(Tarea, Contacto).join(Contacto, Contacto.id == Tarea.contacto_id).where(pendientes())
    if ver == "mias":
        consulta = consulta.where(Tarea.responsable_id == t.contexto.usuario_id)
    if oportunidad_id:
        consulta = consulta.where(Tarea.oportunidad_id == oportunidad_id)
    if contacto_id:
        consulta = consulta.where(Tarea.contacto_id == contacto_id)
    filas = t.db.execute(
        consulta.order_by(Tarea.vence_el, Tarea.creada_en, Tarea.id)
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1)
    ).all()
    quien, dia = nombres(t, {x.responsable_id for x, _ in filas}), hoy()
    return ListaDeTareas(
        filas=[
            TareaFila(
                id=x.id,
                titulo=x.titulo,
                vence_el=x.vence_el,
                cuando="vencida" if x.vence_el < dia else "hoy" if x.vence_el == dia else "despues",
                contacto_id=c.id,
                contacto=c.nombre,
                telefono=c.telefono,
                oportunidad_id=x.oportunidad_id,
                responsable=quien.get(x.responsable_id),
            )
            for x, c in filas[:FILAS_POR_PAGINA]
        ],
        hay_mas=len(filas) > FILAS_POR_PAGINA,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def crear(datos: NuevaTarea, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> dict[str, UUID]:
    if t.db.get(Contacto, datos.contacto_id) is None:
        raise NO_ENCONTRADO
    comprobar_oportunidad(t, datos.contacto_id, datos.oportunidad_id)
    if datos.vence_el < hoy():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Elija hoy o una fecha posterior")
    tarea = Tarea(
        id=uuid4(),
        organization_id=t.contexto.organizacion_id,
        responsable_id=t.contexto.usuario_id,
        **datos.model_dump(),
    )
    t.db.add(tarea)
    t.db.flush()
    registrar(t, accion="tarea.crear", entidad="tarea", entidad_id=tarea.id, despues=datos.model_dump(mode="json"))
    return {"id": tarea.id}


@router.post("/{tarea_id}/hecha", status_code=status.HTTP_204_NO_CONTENT)
def hecha(tarea_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> None:
    tarea = t.db.scalar(select(Tarea).where(Tarea.id == tarea_id).with_for_update())
    if tarea is None:
        raise NO_ENCONTRADO
    if tarea.anulada_en:
        raise HTTPException(status.HTTP_409_CONFLICT, "La oportunidad cambió y esa tarea ya no hace falta")
    if tarea.hecha_en:
        return
    tarea.hecha_en = func.now()
    t.db.flush()
    anotar(
        obra_de(t),
        "cambio",
        f"Tarea hecha: {tarea.titulo}",
        contacto=tarea.contacto_id,
        oportunidad=tarea.oportunidad_id,
    )
    registrar(t, accion="tarea.hacer", entidad="tarea", entidad_id=tarea.id)
