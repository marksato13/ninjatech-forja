"""Oportunidades de venta: el tablero, la ficha y sus cambios."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, SIN_PERMISO, Trabajo, requiere
from nucleo.comun.consultas import activas, nombres
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina, hoy
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on

from crm import reacciones
from crm.comun import Obra, anotar, obra_de
from crm.embudo import ETAPAS, MOTIVOS_DE_PERDIDA, PRIMERA
from crm.historia import ActividadSalida, historia
from crm.modelos import Contacto, Oportunidad, Tarea
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm", tags=["oportunidades"])

POR_COLUMNA = 50
Ver = Literal["mias", "sin_responsable", "todas"]


class Datos(Entrada):
    titulo: str = Field(min_length=3, max_length=160)
    moneda: Literal["PEN", "USD"] = "PEN"
    importe: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    cierre_previsto: date | None = None


class Nueva(Datos):
    contacto_id: UUID


class Movimiento(Entrada):
    # De dónde la movió quien la mueve: si otra persona se adelantó, no se pisa.
    desde: str = Field(max_length=40)
    hasta: str = Field(max_length=40)


class Cierre(Entrada):
    resultado: Literal["ganada", "perdida"]
    motivo: str = Field(default="", max_length=200)


class Reparto(Entrada):
    responsable_id: UUID | None


class ProximaTarea(BaseModel):
    titulo: str
    vence_el: date
    vencida: bool


class OportunidadFila(BaseModel):
    id: UUID
    titulo: str
    contacto_id: UUID
    contacto: str
    empresa: str | None
    etapa: str
    estado: str
    responsable_id: UUID | None
    responsable: str | None
    moneda: str
    importe: Decimal | None
    cierre_previsto: date | None
    creada_en: datetime
    cerrada_en: datetime | None
    dias_en_etapa: int
    detenida: bool
    proxima: ProximaTarea | None


class Total(BaseModel):
    moneda: str
    importe: Decimal


class Columna(BaseModel):
    etapa: str
    cuantas: int
    totales: list[Total]
    filas: list[OportunidadFila]


class Lista(BaseModel):
    filas: list[OportunidadFila]
    hay_mas: bool


class Ficha(OportunidadFila):
    correo: str | None
    telefono: str | None
    no_escribir: bool
    motivo_perdida: str | None
    actividades: list[ActividadSalida]


# ---- Consultas -----------------------------------------------------------------


def sin_responsable(t: Trabajo):
    """Nadie la lleva, o la lleva alguien que ya no tiene acceso."""
    return or_(Oportunidad.responsable_id.is_(None), Oportunidad.responsable_id.not_in(activas(t)))


def detenida():
    """Lleva en su etapa más días de los que esa etapa admite."""
    limite = case({e.clave: e.dias for e in ETAPAS.values()}, value=Oportunidad.etapa, else_=0)
    return (Oportunidad.estado == "abierta") & (Oportunidad.etapa_desde < func.now() - limite * timedelta(days=1))


def _filtro(t: Trabajo, ver: str) -> list:
    if ver == "mias":
        return [Oportunidad.responsable_id == t.contexto.usuario_id]
    return [sin_responsable(t)] if ver == "sin_responsable" else []


def _base():
    dias = func.extract("epoch", func.now() - Oportunidad.etapa_desde) / 86400
    return select(Oportunidad, Contacto, func.floor(dias), detenida()).join(
        Contacto, Contacto.id == Oportunidad.contacto_id
    )


def armar(t: Trabajo, consulta) -> list[dict]:
    filas = t.db.execute(consulta).all()
    ids = [op.id for op, *_ in filas]
    proximas = {
        x.oportunidad_id: x
        for x in t.db.scalars(
            select(Tarea)
            .where(Tarea.oportunidad_id.in_(ids), Tarea.hecha_en.is_(None), Tarea.anulada_en.is_(None))
            .order_by(Tarea.oportunidad_id, Tarea.vence_el, Tarea.creada_en)
            .ext(distinct_on(Tarea.oportunidad_id))
        )
    }
    vigentes = set(t.db.scalars(activas(t)))
    quien = nombres(t, {op.responsable_id for op, *_ in filas})
    salida = []
    for op, c, dias, parada in filas:
        tarea = proximas.get(op.id)
        # Quien ya no tiene acceso no la lleva: hay que volver a repartirla.
        lleva = op.responsable_id if op.responsable_id in vigentes else None
        salida.append(
            {
                **{k: getattr(op, k) for k in ("id", "titulo", "contacto_id", "etapa", "estado", "moneda", "importe")},
                **{k: getattr(op, k) for k in ("cierre_previsto", "creada_en", "cerrada_en")},
                "contacto": c.nombre,
                "empresa": c.empresa,
                "responsable_id": lleva,
                "responsable": quien.get(lleva),
                "dias_en_etapa": int(dias),
                "detenida": parada,
                "proxima": tarea
                and ProximaTarea(titulo=tarea.titulo, vence_el=tarea.vence_el, vencida=tarea.vence_el < hoy()),
            }
        )
    return salida


# ---- Lectura -------------------------------------------------------------------


@router.get("/tablero", response_model=list[Columna])
def tablero(ver: Ver = "mias", t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function")) -> list[Columna]:
    abiertas = [Oportunidad.estado == "abierta", *_filtro(t, ver)]
    cuantas: dict[str, int] = {}
    totales: dict[str, list[Total]] = {}
    resumen = (
        select(Oportunidad.etapa, Oportunidad.moneda, func.count(), func.sum(Oportunidad.importe))
        .where(*abiertas)
        .group_by(Oportunidad.etapa, Oportunidad.moneda)
        .order_by(Oportunidad.moneda)
    )
    for etapa, moneda, n, suma in t.db.execute(resumen):
        cuantas[etapa] = cuantas.get(etapa, 0) + n
        if suma:
            totales.setdefault(etapa, []).append(Total(moneda=moneda, importe=suma))
    return [
        Columna(
            etapa=etapa,
            cuantas=cuantas.get(etapa, 0),
            totales=totales.get(etapa, []),
            filas=armar(
                t,
                _base()
                .where(*abiertas, Oportunidad.etapa == etapa)
                .order_by(Oportunidad.etapa_desde, Oportunidad.id)
                .limit(POR_COLUMNA),
            ),
        )
        for etapa in ETAPAS
    ]


@router.get("/oportunidades", response_model=Lista)
def listar(
    estado: Literal["abierta", "ganada", "perdida"] = "abierta",
    ver: Ver = "todas",
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function"),
) -> Lista:
    orden = Oportunidad.creada_en if estado == "abierta" else Oportunidad.cerrada_en
    filas = armar(
        t,
        _base()
        .where(Oportunidad.estado == estado, *_filtro(t, ver))
        .order_by(orden.desc(), Oportunidad.id)
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1),
    )
    return Lista(filas=filas[:FILAS_POR_PAGINA], hay_mas=len(filas) > FILAS_POR_PAGINA)


@router.get("/oportunidades/{oportunidad_id}", response_model=Ficha)
def ficha(oportunidad_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function")) -> Ficha:
    filas = armar(t, _base().where(Oportunidad.id == oportunidad_id))
    if not filas:
        raise NO_ENCONTRADO
    op = t.db.get(Oportunidad, oportunidad_id)
    c = t.db.get(Contacto, op.contacto_id)
    return Ficha(
        **filas[0],
        correo=c.correo,
        telefono=c.telefono,
        no_escribir=c.no_escribir,
        motivo_perdida=op.motivo_perdida,
        actividades=historia(t, oportunidad=op.id),
    )


# ---- Escritura -----------------------------------------------------------------


def abrir(o: Obra, contacto: Contacto, titulo: str, *, responsable: UUID | None, **datos) -> Oportunidad:
    """Crea la oportunidad en la primera etapa. La usan el formulario y las entradas de interesados."""
    op = Oportunidad(
        id=uuid4(),
        organization_id=o.org,
        contacto_id=contacto.id,
        titulo=titulo,
        etapa=PRIMERA,
        responsable_id=responsable,
        creada_por=o.actor,
        **datos,
    )
    o.db.add(op)
    o.db.flush()
    anotar(o, "cambio", f"Oportunidad creada: {titulo}", contacto=contacto.id, oportunidad=op.id)
    reacciones.al_entrar(o, op, contacto)
    return op


def _bloquear(t: Trabajo, oportunidad_id: UUID, *, estado: str = "abierta") -> tuple[Oportunidad, Contacto]:
    op = t.db.scalar(select(Oportunidad).where(Oportunidad.id == oportunidad_id).with_for_update())
    if op is None:
        raise NO_ENCONTRADO
    if (op.estado == "abierta") != (estado == "abierta"):
        ya = "ya está cerrada" if estado == "abierta" else "sigue abierta"
        raise HTTPException(status.HTTP_409_CONFLICT, f"La oportunidad {ya}")
    return op, t.db.get(Contacto, op.contacto_id)


def _guardar(t: Trabajo, op: Oportunidad, accion: str, texto: str, antes: dict, despues: dict) -> Ficha:
    t.db.flush()
    anotar(obra_de(t), "cambio", texto, contacto=op.contacto_id, oportunidad=op.id)
    registrar(t, accion=f"oportunidad.{accion}", entidad="oportunidad", entidad_id=op.id, antes=antes, despues=despues)
    t.db.expire_all()
    return ficha(op.id, t)


@router.post("/oportunidades", response_model=Ficha, status_code=status.HTTP_201_CREATED)
def crear(datos: Nueva, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> Ficha:
    contacto = t.db.get(Contacto, datos.contacto_id)
    if contacto is None:
        raise NO_ENCONTRADO
    campos = datos.model_dump(exclude={"contacto_id", "titulo"})
    op = abrir(obra_de(t), contacto, datos.titulo, responsable=t.contexto.usuario_id, **campos)
    registrar(
        t,
        accion="oportunidad.crear",
        entidad="oportunidad",
        entidad_id=op.id,
        despues=datos.model_dump(mode="json"),
    )
    t.db.expire_all()
    return ficha(op.id, t)


@router.put("/oportunidades/{oportunidad_id}", response_model=Ficha)
def cambiar(
    oportunidad_id: UUID, datos: Datos, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> Ficha:
    op, _ = _bloquear(t, oportunidad_id)
    antes = Datos.model_validate({k: getattr(op, k) for k in Datos.model_fields}).model_dump(mode="json")
    despues = datos.model_dump(mode="json")
    for campo, valor in datos:
        setattr(op, campo, valor)
    return _guardar(t, op, "cambiar", "Cambió los datos de la oportunidad", antes, despues)


@router.post("/oportunidades/{oportunidad_id}/mover", response_model=Ficha)
def mover(
    oportunidad_id: UUID, datos: Movimiento, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> Ficha:
    if datos.hasta not in ETAPAS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Elija una etapa del embudo")
    op, contacto = _bloquear(t, oportunidad_id)
    if op.etapa == datos.hasta:
        return ficha(op.id, t)
    if op.etapa != datos.desde:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Otra persona ya la movió a «{ETAPAS[op.etapa].nombre}». Actualice la página"
        )
    op.etapa, op.etapa_desde = datos.hasta, func.now()
    t.db.flush()
    reacciones.al_mover(obra_de(t), op, contacto)
    texto = f"De «{ETAPAS[datos.desde].nombre}» a «{ETAPAS[datos.hasta].nombre}»"
    return _guardar(t, op, "mover", texto, {"etapa": datos.desde}, {"etapa": datos.hasta})


@router.post("/oportunidades/{oportunidad_id}/cerrar", response_model=Ficha)
def cerrar(
    oportunidad_id: UUID, datos: Cierre, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> Ficha:
    perdida = datos.resultado == "perdida"
    if perdida and datos.motivo not in MOTIVOS_DE_PERDIDA:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Elija por qué se perdió")
    op, contacto = _bloquear(t, oportunidad_id)
    op.estado, op.cerrada_en = datos.resultado, func.now()
    op.motivo_perdida = datos.motivo if perdida else None
    t.db.flush()
    reacciones.al_cerrar(obra_de(t), op, contacto)
    texto = f"Perdida: {datos.motivo}" if perdida else "Ganada"
    despues = {"estado": op.estado, "motivo": op.motivo_perdida}
    return _guardar(t, op, "cerrar", texto, {"estado": "abierta"}, despues)


@router.post("/oportunidades/{oportunidad_id}/reabrir", response_model=Ficha)
def reabrir(oportunidad_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")) -> Ficha:
    op, contacto = _bloquear(t, oportunidad_id, estado="cerrada")
    antes = {"estado": op.estado, "motivo": op.motivo_perdida}
    op.estado, op.cerrada_en, op.motivo_perdida, op.etapa_desde = "abierta", None, None, func.now()
    t.db.flush()
    reacciones.al_reabrir(obra_de(t), op, contacto)
    return _guardar(t, op, "reabrir", "Reabierta", antes, {"estado": "abierta"})


@router.post("/oportunidades/{oportunidad_id}/responsable", response_model=Ficha)
def asignar(
    oportunidad_id: UUID, datos: Reparto, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> Ficha:
    op, contacto = _bloquear(t, oportunidad_id)
    vigentes = set(t.db.scalars(activas(t)))
    libre = op.responsable_id not in vigentes
    # Cualquiera puede quedarse con una que no lleva nadie. Repartirlas es de quien administra.
    if PermisoCrm.ASIGNAR not in t.contexto.permisos and not (libre and datos.responsable_id == t.contexto.usuario_id):
        raise SIN_PERMISO
    if datos.responsable_id is not None and datos.responsable_id not in vigentes:
        raise HTTPException(status.HTTP_409_CONFLICT, "Esa persona no tiene acceso")
    antes, op.responsable_id = op.responsable_id, datos.responsable_id
    t.db.flush()
    if antes != op.responsable_id:
        reacciones.al_asignar(obra_de(t), op, contacto)
    nombre = nombres(t, {op.responsable_id}).get(op.responsable_id)
    texto = f"La lleva {nombre}" if nombre else "Quedó sin responsable"
    return _guardar(
        t,
        op,
        "asignar",
        texto,
        {"responsable": antes and str(antes)},
        {"responsable": op.responsable_id and str(op.responsable_id)},
    )
