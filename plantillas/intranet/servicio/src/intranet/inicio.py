"""Lo que le toca a quien entra, y el buscador."""

from fastapi import APIRouter, Depends, Query
from nucleo.auth.guardia import Trabajo, requiere
from pydantic import BaseModel
from sqlalchemy import func, select

from intranet import comunicados, documentos, personas, tramites
from intranet.comun import area_propia, es_admin
from intranet.modelos import Ficha
from intranet.permisos import PermisoIntranet

router = APIRouter(prefix="/intranet", tags=["inicio"])

POR_GRUPO = 20


class Resumen(BaseModel):
    permisos: list[str]
    area: str | None
    areas: list[str]
    tramites_por_decidir: int
    comunicados_por_confirmar: int
    documentos_por_aprobar: int


class Hallazgos(BaseModel):
    personas: list[personas.Persona]
    documentos: list[documentos.DocumentoFila]
    comunicados: list[comunicados.ComunicadoFila]


@router.get("/resumen", response_model=Resumen)
def resumen(t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")) -> Resumen:
    por_aprobar = 0
    if es_admin(t):
        por_aprobar = t.db.scalar(
            select(func.count()).select_from(documentos.consulta(t, "por_aprobar").order_by(None).subquery())
        )
    return Resumen(
        permisos=sorted(p.value for p in t.contexto.permisos),
        area=area_propia(t),
        areas=list(t.db.scalars(select(Ficha.area).where(Ficha.area.is_not(None)).distinct().order_by(Ficha.area))),
        tramites_por_decidir=tramites.cuantos_por_decidir(t),
        comunicados_por_confirmar=comunicados.cuantos_por_confirmar(t),
        documentos_por_aprobar=por_aprobar,
    )


@router.get("/buscar", response_model=Hallazgos)
def buscar(
    q: str = Query(min_length=2, max_length=100),
    t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function"),
) -> Hallazgos:
    """Cada módulo busca solo en lo que esa persona ya puede ver."""
    palabras = q.split()[:8]
    if not palabras:
        return Hallazgos(personas=[], documentos=[], comunicados=[])
    return Hallazgos(
        personas=personas.buscar(t, palabras, POR_GRUPO),
        documentos=documentos.buscar(t, palabras, POR_GRUPO),
        comunicados=comunicados.buscar(t, palabras, POR_GRUPO),
    )
