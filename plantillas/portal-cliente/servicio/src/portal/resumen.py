"""Lo que se ve al entrar: qué espera respuesta y qué falta pagar."""

from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from nucleo.auth.guardia import Trabajo, requiere
from nucleo.modelos import Cliente
from pydantic import BaseModel
from sqlalchemy import func, select

from portal.comun import hoy
from portal.modelos import Cobro, Solicitud
from portal.permisos import PermisoPortal

router = APIRouter(prefix="/portal/resumen", tags=["resumen"])


class PorPagar(BaseModel):
    moneda: str
    total: Decimal
    vencido: Decimal


class Resumen(BaseModel):
    vista: Literal["equipo", "cliente"]
    permisos: list[str]
    cliente: str | None
    # Solicitudes que esperan a quien mira: al equipo o al cliente.
    esperan_respuesta: int
    abiertas: int
    por_pagar: list[PorPagar]


@router.get("", response_model=Resumen)
def resumen(t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function")) -> Resumen:
    propio = t.contexto.cliente_id
    esperan = ("esperando_cliente",) if propio else ("recibida", "en_curso")
    abiertas, espera = t.db.execute(
        select(
            func.count().filter(Solicitud.estado != "resuelta"), func.count().filter(Solicitud.estado.in_(esperan))
        ).select_from(Solicitud)
    ).one()
    montos = t.db.execute(
        select(
            Cobro.moneda,
            func.sum(Cobro.importe),
            func.coalesce(func.sum(Cobro.importe).filter(Cobro.vence_el < hoy()), Decimal("0.00")),
        )
        .where(Cobro.estado == "pendiente")
        .group_by(Cobro.moneda)
        .order_by(Cobro.moneda)
    )
    return Resumen(
        vista="cliente" if propio else "equipo",
        permisos=sorted(t.contexto.permisos),
        cliente=t.db.scalar(select(Cliente.razon_social).where(Cliente.id == propio)) if propio else None,
        esperan_respuesta=espera,
        abiertas=abiertas,
        por_pagar=[PorPagar(moneda=m, total=total, vencido=v) for m, total, v in montos],
    )
