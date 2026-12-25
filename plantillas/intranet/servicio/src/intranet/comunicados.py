"""Avisos internos: a quién llegan y quién confirmó que los leyó."""

from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.consultas import activas, contiene
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina
from nucleo.modelos import Usuario
from pydantic import BaseModel, Field
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert

from intranet.comun import area_propia, es_admin
from intranet.modelos import Comunicado, Ficha, Lectura
from intranet.permisos import PermisoIntranet

router = APIRouter(prefix="/intranet/comunicados", tags=["comunicados"])


class NuevoComunicado(Entrada):
    titulo: str = Field(min_length=3, max_length=160)
    texto: str = Field(min_length=1, max_length=8000)
    area: str | None = Field(default=None, max_length=80)
    pide_confirmar: bool = False


class ComunicadoFila(BaseModel):
    id: UUID
    titulo: str
    area: str | None
    autor: str
    publicado_en: datetime
    # Lo que le toca a quien mira: confirmar un aviso que se lo pide.
    por_confirmar: bool


class ComunicadoDetalle(ComunicadoFila):
    texto: str
    pide_confirmar: bool
    # Solo para quien publica: quiénes faltan.
    destinatarios: int | None = None
    faltan: list[str] | None = None


class ListaDeComunicados(BaseModel):
    filas: list[ComunicadoFila]
    hay_mas: bool


def _consulta(t: Trabajo):
    yo, area = t.contexto.usuario_id, area_propia(t)
    me_llega = or_(Comunicado.area.is_(None), Comunicado.area == area) if area else Comunicado.area.is_(None)
    leido = exists().where(Lectura.comunicado_id == Comunicado.id, Lectura.usuario_id == yo).correlate(Comunicado)
    falta = and_(Comunicado.pide_confirmar, Comunicado.autor_id != yo, me_llega, ~leido)
    consulta = (
        select(Comunicado, Usuario.nombre, falta.label("falta"))
        .join(Usuario, Usuario.id == Comunicado.autor_id)
        .where(Comunicado.retirado_en.is_(None))
        .order_by(Comunicado.publicado_en.desc(), Comunicado.id)
    )
    return (consulta if es_admin(t) else consulta.where(me_llega)), falta


def _fila(c: Comunicado, autor: str, falta: bool) -> dict:
    return {
        "id": c.id,
        "titulo": c.titulo,
        "area": c.area,
        "autor": autor,
        "publicado_en": c.publicado_en,
        "por_confirmar": falta,
    }


def cuantos_por_confirmar(t: Trabajo) -> int:
    consulta, falta = _consulta(t)
    return t.db.scalar(select(func.count()).select_from(consulta.where(falta).subquery()))


def buscar(t: Trabajo, palabras: list[str], limite: int) -> list[ComunicadoFila]:
    consulta, _ = _consulta(t)
    todo = func.concat_ws(" ", Comunicado.titulo, Comunicado.texto)
    return [ComunicadoFila(**_fila(*f)) for f in t.db.execute(consulta.where(contiene(todo, palabras)).limit(limite))]


@router.get("", response_model=ListaDeComunicados)
def listar(
    pagina: int = Pagina, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")
) -> ListaDeComunicados:
    consulta, _ = _consulta(t)
    filas = t.db.execute(consulta.offset((pagina - 1) * FILAS_POR_PAGINA).limit(FILAS_POR_PAGINA + 1)).all()
    return ListaDeComunicados(
        filas=[ComunicadoFila(**_fila(*f)) for f in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA
    )


@router.get("/{comunicado_id}", response_model=ComunicadoDetalle)
def detalle(
    comunicado_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")
) -> ComunicadoDetalle:
    consulta, _ = _consulta(t)
    fila = t.db.execute(consulta.where(Comunicado.id == comunicado_id)).first()
    if fila is None:
        raise NO_ENCONTRADO
    c = fila[0]
    salida = ComunicadoDetalle(**_fila(*fila), texto=c.texto, pide_confirmar=c.pide_confirmar)
    if es_admin(t) and c.pide_confirmar:
        destino = select(Usuario.id, Usuario.nombre).where(Usuario.id.in_(activas(t)), Usuario.id != c.autor_id)
        if c.area:
            destino = destino.join(Ficha, Ficha.usuario_id == Usuario.id).where(Ficha.area == c.area)
        leyeron = set(t.db.scalars(select(Lectura.usuario_id).where(Lectura.comunicado_id == c.id)))
        personas = t.db.execute(destino.order_by(Usuario.nombre)).all()
        salida.destinatarios = len(personas)
        salida.faltan = [nombre for i, nombre in personas if i not in leyeron]
    return salida


@router.post("", response_model=ComunicadoDetalle, status_code=status.HTTP_201_CREATED)
def publicar(
    datos: NuevoComunicado, t: Trabajo = Depends(requiere(PermisoIntranet.COMUNICADO_PUBLICAR), scope="function")
) -> ComunicadoDetalle:
    area = datos.area or None
    if area and t.db.scalar(select(Ficha.usuario_id).where(Ficha.area == area).limit(1)) is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "No hay nadie en esa área")
    c = Comunicado(
        id=uuid4(),
        organization_id=t.contexto.organizacion_id,
        titulo=datos.titulo,
        texto=datos.texto,
        area=area,
        pide_confirmar=datos.pide_confirmar,
        autor_id=t.contexto.usuario_id,
    )
    t.db.add(c)
    t.db.flush()
    registrar(
        t,
        accion="comunicado.publicar",
        entidad="comunicado",
        entidad_id=c.id,
        despues={"titulo": c.titulo, "area": area, "pide_confirmar": c.pide_confirmar},
    )
    return detalle(c.id, t)


@router.post("/{comunicado_id}/confirmar", status_code=status.HTTP_204_NO_CONTENT)
def confirmar(comunicado_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")) -> None:
    """Repetirlo no cambia nada: queda la primera fecha."""
    if not detalle(comunicado_id, t).pide_confirmar:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este comunicado no pide confirmación")
    t.db.execute(
        insert(Lectura)
        .values(
            organization_id=t.contexto.organizacion_id,
            comunicado_id=comunicado_id,
            usuario_id=t.contexto.usuario_id,
        )
        .on_conflict_do_nothing()
    )


@router.post("/{comunicado_id}/retirar", status_code=status.HTTP_204_NO_CONTENT)
def retirar(
    comunicado_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.COMUNICADO_PUBLICAR), scope="function")
) -> None:
    detalle(comunicado_id, t)
    c = t.db.get(Comunicado, comunicado_id, with_for_update=True)
    c.retirado_en = func.now()
    t.db.flush()
    registrar(t, accion="comunicado.retirar", entidad="comunicado", entidad_id=comunicado_id)
