"""Solicitudes de soporte y su conversación."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.modelos import Cliente, Usuario
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text

from portal.comun import FILAS_POR_PAGINA, Entrada, Pagina, cliente_destino
from portal.modelos import Mensaje, Solicitud
from portal.permisos import PermisoPortal

router = APIRouter(prefix="/portal/solicitudes", tags=["solicitudes"])

Estado = Literal["recibida", "en_curso", "esperando_cliente", "resuelta"]


class NuevaSolicitud(Entrada):
    asunto: str = Field(min_length=3, max_length=160)
    texto: str = Field(min_length=1, max_length=4000)
    cliente_id: UUID | None = None


class NuevoMensaje(Entrada):
    texto: str = Field(min_length=1, max_length=4000)
    # Solo cuenta si escribe el equipo: en qué queda la solicitud.
    estado: Estado | None = None


class SolicitudSalida(BaseModel):
    id: UUID
    numero: int
    asunto: str
    estado: str
    cliente_id: UUID
    cliente: str
    creada_en: datetime
    actualizada_en: datetime


class MensajeSalida(BaseModel):
    id: UUID
    autor: str
    del_equipo: bool
    texto: str
    creado_en: datetime


class SolicitudConMensajes(SolicitudSalida):
    mensajes: list[MensajeSalida]


class ListaDeSolicitudes(BaseModel):
    filas: list[SolicitudSalida]
    hay_mas: bool


def _salida(s: Solicitud, cliente: str) -> dict:
    return {
        "id": s.id,
        "numero": s.numero,
        "asunto": s.asunto,
        "estado": s.estado,
        "cliente_id": s.cliente_id,
        "cliente": cliente,
        "creada_en": s.creada_en,
        "actualizada_en": s.actualizada_en,
    }


def _escribir(t: Trabajo, s: Solicitud, texto: str) -> None:
    t.db.add(
        Mensaje(
            organization_id=s.organization_id,
            cliente_id=s.cliente_id,
            solicitud_id=s.id,
            autor_id=t.contexto.usuario_id,
            del_equipo=t.contexto.cliente_id is None,
            texto=texto,
        )
    )
    t.db.flush()


def _detalle(t: Trabajo, solicitud_id: UUID) -> SolicitudConMensajes:
    fila = t.db.execute(
        select(Solicitud, Cliente.razon_social)
        .join(Cliente, Cliente.id == Solicitud.cliente_id)
        .where(Solicitud.id == solicitud_id)
        .execution_options(populate_existing=True)
    ).first()
    if fila is None:
        raise NO_ENCONTRADO
    mensajes = t.db.execute(
        select(Mensaje, Usuario.nombre)
        .join(Usuario, Usuario.id == Mensaje.autor_id)
        .where(Mensaje.solicitud_id == solicitud_id)
        .order_by(Mensaje.creado_en, Mensaje.id)
    )
    return SolicitudConMensajes(
        **_salida(*fila),
        mensajes=[
            MensajeSalida(id=m.id, autor=n, del_equipo=m.del_equipo, texto=m.texto, creado_en=m.creado_en)
            for m, n in mensajes
        ],
    )


@router.get("", response_model=ListaDeSolicitudes)
def listar(
    ver: Literal["abiertas", "resueltas", "todas"] = "abiertas",
    cliente_id: UUID | None = None,
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function"),
) -> ListaDeSolicitudes:
    consulta = (
        select(Solicitud, Cliente.razon_social)
        .join(Cliente, Cliente.id == Solicitud.cliente_id)
        .order_by(Solicitud.actualizada_en.desc(), Solicitud.numero.desc())
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1)
    )
    if ver != "todas":
        consulta = consulta.where((Solicitud.estado == "resuelta") == (ver == "resueltas"))
    if cliente_id is not None:
        consulta = consulta.where(Solicitud.cliente_id == cliente_id)
    filas = t.db.execute(consulta).all()
    return ListaDeSolicitudes(
        filas=[SolicitudSalida(**_salida(*f)) for f in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA
    )


@router.post("", response_model=SolicitudConMensajes, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevaSolicitud, t: Trabajo = Depends(requiere(PermisoPortal.SOLICITUD_ESCRIBIR), scope="function")
) -> SolicitudConMensajes:
    cliente_id = cliente_destino(t, datos.cliente_id)
    org = t.contexto.organizacion_id
    # El bloqueo de esta fila ordena dos altas simultáneas: no se repite un número.
    numero = t.db.scalar(
        text(
            "INSERT INTO contadores_solicitud (organization_id, ultimo) VALUES (:o, 1)"
            " ON CONFLICT (organization_id) DO UPDATE SET ultimo = contadores_solicitud.ultimo + 1 RETURNING ultimo"
        ),
        {"o": org},
    )
    s = Solicitud(
        organization_id=org,
        cliente_id=cliente_id,
        numero=numero,
        asunto=datos.asunto,
        estado="recibida",
        creada_por=t.contexto.usuario_id,
    )
    t.db.add(s)
    t.db.flush()
    _escribir(t, s, datos.texto)
    registrar(
        t,
        accion="solicitud.crear",
        entidad="solicitud",
        entidad_id=s.id,
        despues={"numero": numero, "asunto": s.asunto, "cliente_id": str(cliente_id)},
    )
    return _detalle(t, s.id)


@router.get("/{solicitud_id}", response_model=SolicitudConMensajes)
def ver(
    solicitud_id: UUID, t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function")
) -> SolicitudConMensajes:
    return _detalle(t, solicitud_id)


@router.post("/{solicitud_id}/mensajes", response_model=SolicitudConMensajes, status_code=status.HTTP_201_CREATED)
def responder(
    solicitud_id: UUID,
    datos: NuevoMensaje,
    t: Trabajo = Depends(requiere(PermisoPortal.SOLICITUD_ESCRIBIR), scope="function"),
) -> SolicitudConMensajes:
    s = t.db.scalar(select(Solicitud).where(Solicitud.id == solicitud_id).with_for_update())
    if s is None:
        raise NO_ENCONTRADO
    antes = s.estado
    if PermisoPortal.SOLICITUD_GESTIONAR in t.contexto.permisos:
        s.estado = datos.estado or ("en_curso" if antes == "recibida" else antes)
    elif antes in ("esperando_cliente", "resuelta"):
        # El cliente contestó, o lo resuelto no lo estaba: vuelve al equipo.
        s.estado = "en_curso"
    s.actualizada_en = func.now()
    _escribir(t, s, datos.texto)
    registrar(
        t,
        accion="solicitud.responder",
        entidad="solicitud",
        entidad_id=s.id,
        antes={"estado": antes},
        despues={"estado": s.estado},
    )
    return _detalle(t, s.id)
