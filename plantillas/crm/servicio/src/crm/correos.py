"""Lo que salió, lo que espera y lo que no se pudo mandar."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.entrada import FILAS_POR_PAGINA, Pagina
from pydantic import BaseModel
from sqlalchemy import func, select

from crm.modelos import Contacto, Envio
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm/envios", tags=["envíos"])

ESTADOS = {"fallidos": ("fallido",), "en_espera": ("pendiente", "enviando")}


class EnvioFila(BaseModel):
    id: UUID
    canal: str
    asunto: str
    destino: str
    contacto_id: UUID | None
    contacto: str | None
    estado: str
    intentos: int
    ultimo_error: str | None
    creado_en: datetime


class ListaDeEnvios(BaseModel):
    filas: list[EnvioFila]
    hay_mas: bool


@router.get("", response_model=ListaDeEnvios)
def listar(
    ver: Literal["fallidos", "en_espera", "todos"] = "todos",
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function"),
) -> ListaDeEnvios:
    consulta = select(Envio, Contacto.nombre).outerjoin(Contacto, Contacto.id == Envio.contacto_id)
    if ver != "todos":
        consulta = consulta.where(Envio.estado.in_(ESTADOS[ver]))
    filas = t.db.execute(
        consulta.order_by(Envio.creado_en.desc(), Envio.id)
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1)
    ).all()
    campos = set(EnvioFila.model_fields) - {"contacto"}
    return ListaDeEnvios(
        filas=[
            EnvioFila(**{k: getattr(e, k) for k in campos}, contacto=nombre) for e, nombre in filas[:FILAS_POR_PAGINA]
        ],
        hay_mas=len(filas) > FILAS_POR_PAGINA,
    )


def _resolver(t: Trabajo, envio_id: UUID, accion: str, **cambios) -> None:
    e = t.db.scalar(select(Envio).where(Envio.id == envio_id).with_for_update())
    if e is None:
        raise NO_ENCONTRADO
    if e.estado != "fallido":
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese envío ya no está fallido")
    for campo, valor in cambios.items():
        setattr(e, campo, valor)
    t.db.flush()
    registrar(t, accion=f"envio.{accion}", entidad="envio", entidad_id=e.id)


@router.post("/{envio_id}/reintentar", status_code=status.HTTP_204_NO_CONTENT)
def reintentar(envio_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> None:
    _resolver(t, envio_id, "reintentar", estado="pendiente", intentos=0, proximo_en=func.now(), terminado_en=None)


@router.post("/{envio_id}/descartar", status_code=status.HTTP_204_NO_CONTENT)
def descartar(envio_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> None:
    _resolver(t, envio_id, "descartar", estado="descartado")
