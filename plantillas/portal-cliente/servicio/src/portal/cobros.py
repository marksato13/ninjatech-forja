"""Estado de pagos. El portal informa; no mueve dinero ni emite comprobantes."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.modelos import Cliente
from pydantic import BaseModel, Field
from sqlalchemy import case, select

from portal.comun import FILAS_POR_PAGINA, Entrada, Pagina, cliente_destino, hoy
from portal.modelos import Cobro
from portal.permisos import PermisoPortal

router = APIRouter(prefix="/portal/cobros", tags=["cobros"])


class NuevoCobro(Entrada):
    cliente_id: UUID
    concepto: str = Field(min_length=3, max_length=200)
    moneda: Literal["PEN", "USD"] = "PEN"
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    vence_el: date


class Pago(Entrada):
    pagado_el: date
    referencia: str | None = Field(default=None, max_length=100)


class CobroSalida(BaseModel):
    id: UUID
    concepto: str
    moneda: str
    importe: Decimal
    vence_el: date
    # pendiente, vencido, pagado o anulado. «vencido» se calcula: no se guarda.
    estado: str
    pagado_el: date | None
    referencia: str | None
    cliente_id: UUID
    cliente: str
    creado_en: datetime


class ListaDeCobros(BaseModel):
    filas: list[CobroSalida]
    hay_mas: bool


def _salida(c: Cobro, cliente: str) -> CobroSalida:
    return CobroSalida(
        id=c.id,
        concepto=c.concepto,
        moneda=c.moneda,
        importe=c.importe,
        vence_el=c.vence_el,
        estado="vencido" if c.estado == "pendiente" and c.vence_el < hoy() else c.estado,
        pagado_el=c.pagado_el,
        referencia=c.referencia,
        cliente_id=c.cliente_id,
        cliente=cliente,
        creado_en=c.creado_en,
    )


@router.get("", response_model=ListaDeCobros)
def listar(
    ver: Literal["pendientes", "todos"] = "todos",
    cliente_id: UUID | None = None,
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function"),
) -> ListaDeCobros:
    # Primero lo que falta pagar, de lo más antiguo a lo más nuevo; después, lo cerrado.
    consulta = (
        select(Cobro, Cliente.razon_social)
        .join(Cliente, Cliente.id == Cobro.cliente_id)
        .order_by(
            Cobro.estado != "pendiente",
            case((Cobro.estado == "pendiente", Cobro.vence_el)),
            Cobro.vence_el.desc(),
            Cobro.id,
        )
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1)
    )
    if ver == "pendientes":
        consulta = consulta.where(Cobro.estado == "pendiente")
    if cliente_id is not None:
        consulta = consulta.where(Cobro.cliente_id == cliente_id)
    filas = t.db.execute(consulta).all()
    return ListaDeCobros(filas=[_salida(*f) for f in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA)


@router.post("", response_model=CobroSalida, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevoCobro, t: Trabajo = Depends(requiere(PermisoPortal.COBRO_GESTIONAR), scope="function")
) -> CobroSalida:
    cliente_id = cliente_destino(t, datos.cliente_id)
    c = Cobro(
        organization_id=t.contexto.organizacion_id,
        cliente_id=cliente_id,
        concepto=datos.concepto,
        moneda=datos.moneda,
        importe=datos.importe,
        vence_el=datos.vence_el,
        estado="pendiente",
        creado_por=t.contexto.usuario_id,
    )
    t.db.add(c)
    t.db.flush()
    registrar(
        t,
        accion="cobro.crear",
        entidad="cobro",
        entidad_id=c.id,
        despues={"importe": str(c.importe), "moneda": c.moneda, "cliente_id": str(cliente_id)},
    )
    return _salida(c, t.db.scalar(select(Cliente.razon_social).where(Cliente.id == cliente_id)))


def _cerrar(t: Trabajo, cobro_id: UUID, estado: str, pago: Pago | None = None) -> CobroSalida:
    c = t.db.scalar(select(Cobro).where(Cobro.id == cobro_id).with_for_update())
    if c is None:
        raise NO_ENCONTRADO
    if c.estado != "pendiente":
        raise HTTPException(status.HTTP_409_CONFLICT, f"El cobro ya está {c.estado}")
    c.estado = estado
    if pago is not None:
        if pago.pagado_el > hoy():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La fecha de pago no puede ser futura")
        c.pagado_el, c.referencia = pago.pagado_el, pago.referencia or None
    t.db.flush()
    registrar(
        t,
        accion=f"cobro.{estado}",
        entidad="cobro",
        entidad_id=c.id,
        antes={"estado": "pendiente"},
        despues={"estado": estado, "referencia": c.referencia},
    )
    return _salida(c, t.db.scalar(select(Cliente.razon_social).where(Cliente.id == c.cliente_id)))


@router.post("/{cobro_id}/pagado", response_model=CobroSalida)
def marcar_pagado(
    cobro_id: UUID, datos: Pago, t: Trabajo = Depends(requiere(PermisoPortal.COBRO_GESTIONAR), scope="function")
) -> CobroSalida:
    return _cerrar(t, cobro_id, "pagado", datos)


@router.post("/{cobro_id}/anular", response_model=CobroSalida)
def anular(
    cobro_id: UUID, t: Trabajo = Depends(requiere(PermisoPortal.COBRO_GESTIONAR), scope="function")
) -> CobroSalida:
    return _cerrar(t, cobro_id, "anulado")
