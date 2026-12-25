"""Directorio: quién es quién, su área y a quién reporta."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.consultas import contiene
from nucleo.comun.entrada import Entrada
from nucleo.modelos import Membresia, Usuario
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from intranet.comun import es_admin
from intranet.modelos import Ficha
from intranet.permisos import PermisoIntranet

router = APIRouter(prefix="/intranet/personas", tags=["personas"])

Jefe = aliased(Usuario)


class Persona(BaseModel):
    id: UUID
    membresia_id: UUID
    nombre: str
    correo: str
    rol: str
    con_acceso: bool
    area: str | None
    cargo: str | None
    telefono: str | None
    jefe_id: UUID | None
    jefe: str | None


class CambioDeFicha(Entrada):
    area: str | None = Field(default=None, max_length=80)
    cargo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=40)
    jefe_id: UUID | None = None


def _consulta(t: Trabajo):
    consulta = (
        select(Membresia, Usuario, Ficha, Jefe.nombre)
        .join(Usuario, Usuario.id == Membresia.usuario_id)
        .outerjoin(Ficha, Ficha.usuario_id == Usuario.id)
        .outerjoin(Jefe, Jefe.id == Ficha.jefe_id)
        .where(Membresia.organization_id == t.contexto.organizacion_id)
        .order_by(Usuario.nombre, Usuario.id)
    )
    # Quien ya no trabaja aquí solo lo ve quien administra.
    return consulta if es_admin(t) else consulta.where(Membresia.estado == "activa")


def _persona(m: Membresia, u: Usuario, f: Ficha | None, jefe: str | None) -> Persona:
    return Persona(
        id=u.id,
        membresia_id=m.id,
        nombre=u.nombre,
        correo=u.correo,
        rol=m.rol,
        con_acceso=m.estado == "activa",
        area=f and f.area,
        cargo=f and f.cargo,
        telefono=f and f.telefono,
        jefe_id=f and f.jefe_id,
        jefe=jefe,
    )


def buscar(t: Trabajo, palabras: list[str], limite: int) -> list[Persona]:
    todo = func.concat_ws(" ", Usuario.nombre, Usuario.correo, Ficha.area, Ficha.cargo)
    filas = t.db.execute(_consulta(t).where(Membresia.estado == "activa", contiene(todo, palabras)).limit(limite))
    return [_persona(*f) for f in filas]


@router.get("", response_model=list[Persona])
def listar(
    area: str | None = Query(default=None, max_length=80),
    t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function"),
) -> list[Persona]:
    consulta = _consulta(t)
    if area:
        consulta = consulta.where(Ficha.area == area)
    return [_persona(*f) for f in t.db.execute(consulta)]


@router.get("/{persona_id}", response_model=Persona)
def ver(persona_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")) -> Persona:
    fila = t.db.execute(_consulta(t).where(Usuario.id == persona_id)).first()
    if fila is None:
        raise NO_ENCONTRADO
    return _persona(*fila)


@router.put("/{persona_id}/ficha", response_model=Persona)
def cambiar_ficha(
    persona_id: UUID,
    datos: CambioDeFicha,
    t: Trabajo = Depends(requiere(PermisoIntranet.PERSONA_GESTIONAR), scope="function"),
) -> Persona:
    ver(persona_id, t)
    if datos.jefe_id is not None:
        _comprobar_jefe(t, persona_id, datos.jefe_id)
    f = t.db.get(Ficha, (t.contexto.organizacion_id, persona_id), with_for_update=True)
    nueva = {k: v or None for k, v in datos.model_dump().items()}
    antes = {k: getattr(f, k) for k in nueva} if f else None
    if f is None:
        f = Ficha(organization_id=t.contexto.organizacion_id, usuario_id=persona_id)
        t.db.add(f)
    for campo, valor in nueva.items():
        setattr(f, campo, valor)
    t.db.flush()
    registrar(
        t,
        accion="persona.cambiar_ficha",
        entidad="usuario",
        entidad_id=persona_id,
        antes=antes and _texto(antes),
        despues=_texto(nueva),
    )
    return ver(persona_id, t)


def _texto(datos: dict) -> dict:
    return {k: str(v) if isinstance(v, UUID) else v for k, v in datos.items()}


def _comprobar_jefe(t: Trabajo, persona_id: UUID, jefe_id: UUID) -> None:
    """El jefe trabaja aquí y la cadena de mando no da la vuelta."""
    activo = t.db.scalar(
        select(Membresia.id).where(
            Membresia.organization_id == t.contexto.organizacion_id,
            Membresia.usuario_id == jefe_id,
            Membresia.estado == "activa",
        )
    )
    if activo is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Elija como jefe a alguien con acceso")
    actual: UUID | None = jefe_id
    vistos: set[UUID] = set()
    while actual is not None and actual not in vistos:
        if actual == persona_id:
            raise HTTPException(status.HTTP_409_CONFLICT, "Esa persona ya depende de quien está editando")
        vistos.add(actual)
        actual = t.db.scalar(select(Ficha.jefe_id).where(Ficha.usuario_id == actual))


@router.post("/{persona_id}/devolver-acceso", response_model=Persona)
def devolver_acceso(
    persona_id: UUID,
    t: Trabajo = Depends(requiere(PermisoIntranet.PERSONA_GESTIONAR, reautenticacion=True), scope="function"),
) -> Persona:
    m = t.db.scalar(
        select(Membresia)
        .where(Membresia.organization_id == t.contexto.organizacion_id, Membresia.usuario_id == persona_id)
        .with_for_update()
    )
    if m is None:
        raise NO_ENCONTRADO
    if m.estado != "activa":
        m.estado = "activa"
        t.db.flush()
        registrar(t, accion="persona.devolver_acceso", entidad="membresia", entidad_id=m.id)
    return ver(persona_id, t)
