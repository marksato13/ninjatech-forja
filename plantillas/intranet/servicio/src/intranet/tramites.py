"""Trámites con aprobación por pasos. Los flujos están en `flujos.py`."""

from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.consultas import activas, nombres
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina, hoy
from nucleo.modelos import Membresia
from pydantic import BaseModel, Field
from sqlalchemy import and_, exists, func, or_, select, true

from intranet.comun import area_propia, es_admin
from intranet.flujos import FLUJOS, Paso
from intranet.modelos import Ficha, PasoTramite, Tramite
from intranet.permisos import PermisoIntranet

router = APIRouter(prefix="/intranet", tags=["trámites"])


class FlujoSalida(BaseModel):
    clave: str
    nombre: str
    ayuda: str
    pasos: list[str]


class NuevoTramite(Entrada):
    flujo: str = Field(max_length=40)
    asunto: str = Field(min_length=3, max_length=160)
    detalle: str = Field(min_length=1, max_length=4000)


class Decision(Entrada):
    aprobar: bool
    comentario: str = Field(default="", max_length=1000)


class TramiteFila(BaseModel):
    id: UUID
    nombre_flujo: str
    asunto: str
    estado: str
    solicitante: str
    creado_en: datetime
    # Del paso en curso. Nulos si el trámite ya se cerró.
    paso: str | None
    vence_el: date | None
    vencido: bool


class PasoSalida(BaseModel):
    orden: int
    nombre: str
    aprueba: str
    vence_el: date | None
    vencido: bool
    decision: str | None
    comentario: str | None
    decidido_por: str | None
    decidido_en: datetime | None


class TramiteDetalle(TramiteFila):
    detalle: str
    pasos: list[PasoSalida]
    puede_decidir: bool
    puede_cancelar: bool


class ListaDeTramites(BaseModel):
    filas: list[TramiteFila]
    hay_mas: bool


# ---- Quién puede qué ---------------------------------------------------------


def _le_toca(t: Trabajo):
    """Condición SQL: el paso en curso espera a esta persona. Una sola regla para la lista y la decisión."""
    yo, area = t.contexto.usuario_id, area_propia(t)
    opciones = [PasoTramite.aprobador_id == yo]
    if area:
        opciones.append(and_(PasoTramite.tipo == "area", PasoTramite.area == area))
    if es_admin(t):
        opciones += [PasoTramite.tipo == "admin", PasoTramite.vence_el < hoy()]
    return and_(Tramite.estado == "en_curso", Tramite.solicitante_id != yo, or_(*opciones))


def _puede_ver(t: Trabajo):
    """Quien lo pidió, quien administra y quien aprueba o aprobó alguno de sus pasos."""
    if es_admin(t):
        return true()
    yo, area = t.contexto.usuario_id, area_propia(t)
    pasos = [PasoTramite.aprobador_id == yo, PasoTramite.decidido_por == yo]
    if area:
        pasos.append(PasoTramite.area == area)
    return or_(
        Tramite.solicitante_id == yo,
        exists().where(PasoTramite.tramite_id == Tramite.id, or_(*pasos)).correlate(Tramite),
    )


def _con_paso_actual():
    return select(Tramite, PasoTramite).join(
        PasoTramite, and_(PasoTramite.tramite_id == Tramite.id, PasoTramite.orden == Tramite.paso_actual)
    )


def cuantos_por_decidir(t: Trabajo) -> int:
    return t.db.scalar(select(func.count()).select_from(_con_paso_actual().where(_le_toca(t)).subquery()))


# ---- Lectura -------------------------------------------------------------------


def _fila(tr: Tramite, paso: PasoTramite, quien: dict[UUID, str]) -> dict:
    abierto = tr.estado == "en_curso"
    return {
        "id": tr.id,
        "nombre_flujo": tr.nombre_flujo,
        "asunto": tr.asunto,
        "estado": tr.estado,
        "solicitante": quien[tr.solicitante_id],
        "creado_en": tr.creado_en,
        "paso": paso.nombre if abierto else None,
        "vence_el": paso.vence_el if abierto else None,
        "vencido": abierto and paso.vence_el < hoy(),
    }


@router.get("/flujos", response_model=list[FlujoSalida])
def flujos(t: Trabajo = Depends(requiere(PermisoIntranet.TRAMITE_CREAR), scope="function")) -> list[FlujoSalida]:
    return [
        FlujoSalida(clave=f.clave, nombre=f.nombre, ayuda=f.ayuda, pasos=[p.nombre for p in f.pasos])
        for f in FLUJOS.values()
    ]


@router.get("/tramites", response_model=ListaDeTramites)
def listar(
    ver: Literal["por_decidir", "mios", "todos"] = "mios",
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function"),
) -> ListaDeTramites:
    consulta = _con_paso_actual()
    if ver == "por_decidir":
        consulta = consulta.where(_le_toca(t)).order_by(PasoTramite.vence_el, Tramite.id)
    else:
        condicion = Tramite.solicitante_id == t.contexto.usuario_id if ver == "mios" else _puede_ver(t)
        consulta = consulta.where(condicion).order_by(Tramite.creado_en.desc(), Tramite.id)
    filas = t.db.execute(consulta.offset((pagina - 1) * FILAS_POR_PAGINA).limit(FILAS_POR_PAGINA + 1)).all()
    quien = nombres(t, {tr.solicitante_id for tr, _ in filas})
    return ListaDeTramites(
        filas=[TramiteFila(**_fila(tr, p, quien)) for tr, p in filas[:FILAS_POR_PAGINA]],
        hay_mas=len(filas) > FILAS_POR_PAGINA,
    )


@router.get("/tramites/{tramite_id}", response_model=TramiteDetalle)
def detalle(tramite_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")) -> TramiteDetalle:
    fila = t.db.execute(_con_paso_actual().where(Tramite.id == tramite_id, _puede_ver(t))).first()
    if fila is None:
        raise NO_ENCONTRADO
    tr, actual = fila
    pasos = t.db.scalars(select(PasoTramite).where(PasoTramite.tramite_id == tr.id).order_by(PasoTramite.orden)).all()
    quien = nombres(t, {tr.solicitante_id} | {p.aprobador_id for p in pasos} | {p.decidido_por for p in pasos})

    def aprueba(p: PasoTramite) -> str:
        if p.tipo == "persona":
            return quien[p.aprobador_id]
        return f"Área de {p.area}" if p.tipo == "area" else "Quien administra"

    return TramiteDetalle(
        **_fila(tr, actual, quien),
        detalle=tr.detalle,
        pasos=[
            PasoSalida(
                orden=p.orden,
                nombre=p.nombre,
                aprueba=aprueba(p),
                vence_el=p.vence_el,
                vencido=tr.estado == "en_curso" and p.orden == tr.paso_actual and p.vence_el < hoy(),
                decision=p.decision,
                comentario=p.comentario,
                decidido_por=quien.get(p.decidido_por),
                decidido_en=p.decidido_en,
            )
            for p in pasos
        ],
        puede_decidir=_toca(t, tr.id),
        puede_cancelar=tr.estado == "en_curso" and tr.solicitante_id == t.contexto.usuario_id,
    )


def _toca(t: Trabajo, tramite_id: UUID) -> bool:
    return t.db.execute(_con_paso_actual().where(Tramite.id == tramite_id, _le_toca(t))).first() is not None


# ---- Escritura -----------------------------------------------------------------


def _asignar(t: Trabajo, paso: Paso) -> dict:
    """Convierte la regla del flujo en alguien concreto. Sin candidato, pasa a quien administra."""
    yo = t.contexto.usuario_id
    if paso.aprueba == "jefe":
        jefe = t.db.scalar(select(Ficha.jefe_id).where(Ficha.usuario_id == yo, Ficha.jefe_id.in_(activas(t))))
        if jefe:
            return {"tipo": "persona", "aprobador_id": jefe}
    elif paso.aprueba.startswith("area:"):
        area = paso.aprueba.removeprefix("area:")
        otros = select(Ficha.usuario_id).where(
            Ficha.area == area, Ficha.usuario_id != yo, Ficha.usuario_id.in_(activas(t))
        )
        if t.db.scalar(otros.limit(1)):
            return {"tipo": "area", "area": area}
    otro_admin = activas(t).where(Membresia.rol == "admin", Membresia.usuario_id != yo)
    if t.db.scalar(otro_admin.limit(1)) is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"No hay quien pueda resolver «{paso.nombre}». Avise a quien administra"
        )
    return {"tipo": "admin"}


@router.post("/tramites", response_model=TramiteDetalle, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevoTramite, t: Trabajo = Depends(requiere(PermisoIntranet.TRAMITE_CREAR), scope="function")
) -> TramiteDetalle:
    flujo = FLUJOS.get(datos.flujo)
    if flujo is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Elija el tipo de trámite")
    org = t.contexto.organizacion_id
    pasos = [
        PasoTramite(organization_id=org, orden=i, nombre=p.nombre, dias=p.dias, **_asignar(t, p))
        for i, p in enumerate(flujo.pasos, start=1)
    ]
    tr = Tramite(
        id=uuid4(),
        organization_id=org,
        flujo=flujo.clave,
        nombre_flujo=flujo.nombre,
        asunto=datos.asunto,
        detalle=datos.detalle,
        solicitante_id=t.contexto.usuario_id,
    )
    t.db.add(tr)
    t.db.flush()
    pasos[0].vence_el = hoy() + timedelta(days=pasos[0].dias)
    for paso in pasos:
        paso.tramite_id = tr.id
    t.db.add_all(pasos)
    t.db.flush()
    registrar(
        t,
        accion="tramite.crear",
        entidad="tramite",
        entidad_id=tr.id,
        despues={"flujo": flujo.clave, "asunto": tr.asunto},
    )
    return detalle(tr.id, t)


def _bloquear(t: Trabajo, tramite_id: UUID) -> Tramite:
    tr = t.db.scalar(select(Tramite).where(Tramite.id == tramite_id, _puede_ver(t)).with_for_update())
    if tr is None:
        raise NO_ENCONTRADO
    if tr.estado != "en_curso":
        raise HTTPException(status.HTTP_409_CONFLICT, "El trámite ya está cerrado")
    return tr


@router.post("/tramites/{tramite_id}/decidir", response_model=TramiteDetalle)
def decidir(
    tramite_id: UUID, datos: Decision, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")
) -> TramiteDetalle:
    tr = _bloquear(t, tramite_id)
    if not _toca(t, tramite_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Este paso le corresponde a otra persona")
    if not datos.aprobar and not datos.comentario:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Escriba por qué lo rechaza")
    paso = t.db.get(PasoTramite, (tr.id, tr.paso_actual))
    paso.decision = "aprobado" if datos.aprobar else "rechazado"
    paso.comentario = datos.comentario or None
    paso.decidido_por, paso.decidido_en = t.contexto.usuario_id, func.now()
    siguiente = t.db.get(PasoTramite, (tr.id, tr.paso_actual + 1)) if datos.aprobar else None
    if siguiente is not None:
        tr.paso_actual += 1
        siguiente.vence_el = hoy() + timedelta(days=siguiente.dias)
    else:
        tr.estado, tr.cerrado_en = paso.decision, func.now()
    t.db.flush()
    registrar(
        t,
        accion=f"tramite.{'aprobar' if datos.aprobar else 'rechazar'}_paso",
        entidad="tramite",
        entidad_id=tr.id,
        despues={"paso": paso.orden, "comentario": paso.comentario, "estado": tr.estado},
    )
    t.db.expire_all()
    return detalle(tramite_id, t)


@router.post("/tramites/{tramite_id}/cancelar", response_model=TramiteDetalle)
def cancelar(
    tramite_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.TRAMITE_CREAR), scope="function")
) -> TramiteDetalle:
    tr = _bloquear(t, tramite_id)
    if tr.solicitante_id != t.contexto.usuario_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Solo puede cancelarlo quien lo pidió")
    tr.estado, tr.cerrado_en = "cancelado", func.now()
    t.db.flush()
    registrar(t, accion="tramite.cancelar", entidad="tramite", entidad_id=tr.id)
    return detalle(tramite_id, t)
