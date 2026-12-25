"""Lo que la web necesita en cada página: qué puede hacer quien mira y qué espera."""

from uuid import UUID

from fastapi import APIRouter, Depends
from nucleo.auth.guardia import Trabajo, requiere
from nucleo.comun.consultas import activas
from nucleo.modelos import Usuario
from pydantic import BaseModel
from sqlalchemy import func, select

from crm.embudo import ETAPAS, MOTIVOS_DE_PERDIDA
from crm.modelos import Envio, Oportunidad
from crm.oportunidades import detenida, sin_responsable
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm", tags=["inicio"])


class Opcion(BaseModel):
    clave: str
    nombre: str


class Resumen(BaseModel):
    permisos: list[str]
    etapas: list[Opcion]
    motivos: list[str]
    equipo: list[Opcion]
    sin_responsable: int
    detenidas: int  # de quien mira
    envios_fallidos: int


@router.get("/resumen", response_model=Resumen)
def resumen(t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function")) -> Resumen:
    yo: UUID = t.contexto.usuario_id
    libres, paradas = t.db.execute(
        select(
            func.count().filter(sin_responsable(t)),
            func.count().filter(Oportunidad.responsable_id == yo, detenida()),
        ).where(Oportunidad.estado == "abierta")
    ).one()
    equipo = t.db.execute(select(Usuario.id, Usuario.nombre).where(Usuario.id.in_(activas(t))).order_by(Usuario.nombre))
    return Resumen(
        permisos=sorted(t.contexto.permisos),
        etapas=[Opcion(clave=e.clave, nombre=e.nombre) for e in ETAPAS.values()],
        motivos=list(MOTIVOS_DE_PERDIDA),
        equipo=[Opcion(clave=str(i), nombre=n) for i, n in equipo],
        sin_responsable=libres,
        detenidas=paradas,
        envios_fallidos=t.db.scalar(select(func.count()).where(Envio.estado == "fallido")),
    )
