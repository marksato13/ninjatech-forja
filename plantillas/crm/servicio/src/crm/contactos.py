"""Contactos: personas, con la empresa en la que trabajan, y lo que se habló con cada una."""

import re
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, SIN_PERMISO, Trabajo, requiere
from nucleo.comun.consultas import contiene
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina
from nucleo.modelos import Usuario
from pydantic import AfterValidator, BaseModel, EmailStr, Field, model_validator
from sqlalchemy import func, or_, select

from crm.cola import encolar
from crm.comun import anotar, obra_de
from crm.historia import ActividadSalida, historia
from crm.modelos import Contacto, Oportunidad
from crm.oportunidades import OportunidadFila, _base, armar
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm/contactos", tags=["contactos"])


def _telefono(valor: str) -> str:
    if not re.fullmatch(r"[0-9+() .-]*", valor) or not 6 <= len(re.sub(r"\D", "", valor)) <= 15:
        raise ValueError("Escriba el teléfono solo con números")
    return valor


Correo = Annotated[EmailStr, AfterValidator(str.lower)]
Telefono = Annotated[str, Field(max_length=40), AfterValidator(_telefono)]


class DatosDeContacto(Entrada):
    nombre: str = Field(min_length=2, max_length=200)
    empresa: str | None = Field(default=None, max_length=200)
    correo: Correo | None = None
    telefono: Telefono | None = None

    @model_validator(mode="after")
    def _se_puede_contactar(self) -> Self:
        if not (self.correo or self.telefono):
            raise ValueError("Hace falta un correo o un teléfono")
        return self


class NuevoContacto(DatosDeContacto):
    origen: str = Field(default="Registrado por el equipo", min_length=2, max_length=80)


class NuevaActividad(Entrada):
    tipo: Literal["llamada", "reunion", "nota"]
    texto: str = Field(min_length=1, max_length=4000)
    oportunidad_id: UUID | None = None


class NuevoCorreo(Entrada):
    asunto: str = Field(min_length=3, max_length=160, pattern=r"^[^\r\n]*$")
    texto: str = Field(min_length=1, max_length=10000)
    oportunidad_id: UUID | None = None


class Preferencia(Entrada):
    no_escribir: bool


class ContactoFila(BaseModel):
    id: UUID
    nombre: str
    empresa: str | None
    correo: str | None
    telefono: str | None
    origen: str
    no_escribir: bool
    abiertas: int


class ListaDeContactos(BaseModel):
    filas: list[ContactoFila]
    hay_mas: bool


class ContactoDetalle(ContactoFila):
    oportunidades: list[OportunidadFila]
    actividades: list[ActividadSalida]


def _consulta():
    abiertas = (
        select(func.count())
        .where(Oportunidad.contacto_id == Contacto.id, Oportunidad.estado == "abierta")
        .correlate(Contacto)
        .scalar_subquery()
    )
    return select(Contacto, abiertas)


def _fila(c: Contacto, abiertas: int) -> dict:
    campos = ("id", "nombre", "empresa", "correo", "telefono", "origen", "no_escribir")
    return {**{k: getattr(c, k) for k in campos}, "abiertas": abiertas}


@router.get("", response_model=ListaDeContactos)
def listar(
    q: str = Query(default="", max_length=100),
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function"),
) -> ListaDeContactos:
    consulta = _consulta().order_by(func.lower(Contacto.nombre), Contacto.id)
    if palabras := q.split():
        todo = func.concat_ws(" ", Contacto.nombre, Contacto.empresa, Contacto.correo)
        condicion = contiene(todo, palabras)
        # Un número se busca sin importar cómo se escribió: 999-000-111 o 999000111.
        if len(numero := re.sub(r"\D", "", q)) >= 4:
            condicion = or_(condicion, func.regexp_replace(Contacto.telefono, r"\D", "", "g").contains(numero))
        consulta = consulta.where(condicion)
    filas = t.db.execute(consulta.offset((pagina - 1) * FILAS_POR_PAGINA).limit(FILAS_POR_PAGINA + 1)).all()
    return ListaDeContactos(
        filas=[ContactoFila(**_fila(c, n)) for c, n in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA
    )


@router.get("/{contacto_id}", response_model=ContactoDetalle)
def detalle(contacto_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.LEER), scope="function")) -> ContactoDetalle:
    fila = t.db.execute(_consulta().where(Contacto.id == contacto_id)).first()
    if fila is None:
        raise NO_ENCONTRADO
    de_este = _base().where(Oportunidad.contacto_id == contacto_id).order_by(Oportunidad.creada_en.desc()).limit(50)
    return ContactoDetalle(
        **_fila(*fila), oportunidades=armar(t, de_este), actividades=historia(t, contacto=contacto_id)
    )


def _bloquear(t: Trabajo, contacto_id: UUID) -> Contacto:
    c = t.db.scalar(select(Contacto).where(Contacto.id == contacto_id).with_for_update())
    if c is None:
        raise NO_ENCONTRADO
    return c


def bloquear_correo(db, org: UUID, correo: str) -> None:
    """Dos altas a la vez con el mismo correo pasan de una en una."""
    db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"contacto:{org}:{correo}", 0))))


def _sin_repetir(t: Trabajo, correo: str | None, propio: UUID | None = None) -> None:
    if correo is None:
        return
    bloquear_correo(t.db, t.contexto.organizacion_id, correo)
    otro = t.db.scalar(select(Contacto).where(Contacto.correo == correo))
    if otro and otro.id != propio:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Ese correo ya es de {otro.nombre}")


@router.post("", response_model=ContactoDetalle, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevoContacto, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> ContactoDetalle:
    _sin_repetir(t, datos.correo)
    c = Contacto(
        id=uuid4(),
        organization_id=t.contexto.organizacion_id,
        creado_por=t.contexto.usuario_id,
        **datos.model_dump(),
    )
    t.db.add(c)
    t.db.flush()
    registrar(t, accion="contacto.crear", entidad="contacto", entidad_id=c.id, despues=datos.model_dump())
    return detalle(c.id, t)


@router.put("/{contacto_id}", response_model=ContactoDetalle)
def cambiar(
    contacto_id: UUID, datos: DatosDeContacto, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> ContactoDetalle:
    c = _bloquear(t, contacto_id)
    _sin_repetir(t, datos.correo, c.id)
    antes = {k: getattr(c, k) for k in DatosDeContacto.model_fields}
    for campo, valor in datos:
        setattr(c, campo, valor)
    t.db.flush()
    registrar(
        t, accion="contacto.cambiar", entidad="contacto", entidad_id=c.id, antes=antes, despues=datos.model_dump()
    )
    return detalle(c.id, t)


@router.post("/{contacto_id}/preferencia", response_model=ContactoDetalle)
def preferencia(
    contacto_id: UUID, datos: Preferencia, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> ContactoDetalle:
    """Dejar de escribirle lo marca cualquiera. Volver a escribirle, solo quien administra."""
    if not datos.no_escribir and PermisoCrm.CORREO_VOLVER_A_PERMITIR not in t.contexto.permisos:
        raise SIN_PERMISO
    c = _bloquear(t, contacto_id)
    if c.no_escribir != datos.no_escribir:
        c.no_escribir = datos.no_escribir
        t.db.flush()
        texto = "Pidió no recibir correos" if c.no_escribir else "Aceptó volver a recibir correos"
        anotar(obra_de(t), "cambio", texto, contacto=c.id)
        registrar(
            t,
            accion="contacto.preferencia",
            entidad="contacto",
            entidad_id=c.id,
            despues={"no_escribir": c.no_escribir},
        )
    return detalle(c.id, t)


def comprobar_oportunidad(t: Trabajo, contacto_id: UUID, oportunidad_id: UUID | None) -> None:
    if oportunidad_id is None:
        return
    op = t.db.get(Oportunidad, oportunidad_id)
    if op is None or op.contacto_id != contacto_id:
        raise NO_ENCONTRADO


@router.post("/{contacto_id}/actividades", status_code=status.HTTP_204_NO_CONTENT)
def anotar_actividad(
    contacto_id: UUID, datos: NuevaActividad, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> None:
    if t.db.get(Contacto, contacto_id) is None:
        raise NO_ENCONTRADO
    comprobar_oportunidad(t, contacto_id, datos.oportunidad_id)
    anotar(obra_de(t), datos.tipo, datos.texto, contacto=contacto_id, oportunidad=datos.oportunidad_id)


@router.post("/{contacto_id}/correos", status_code=status.HTTP_202_ACCEPTED)
def escribir(
    contacto_id: UUID, datos: NuevoCorreo, t: Trabajo = Depends(requiere(PermisoCrm.ESCRIBIR), scope="function")
) -> dict[str, UUID]:
    """Deja el correo en la cola y responde. Lo manda el trabajador."""
    c = _bloquear(t, contacto_id)
    comprobar_oportunidad(t, contacto_id, datos.oportunidad_id)
    if c.no_escribir:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{c.nombre} pidió no recibir correos")
    if c.correo is None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{c.nombre} no tiene un correo registrado")
    o = obra_de(t)
    propio = t.db.scalar(select(Usuario.correo).where(Usuario.id == o.actor))
    envio = encolar(o, "correo", c.correo, datos.asunto, datos.texto, contacto=c.id, responder_a=propio)
    anotar(o, "correo", datos.texto, contacto=c.id, oportunidad=datos.oportunidad_id, envio=envio)
    registrar(t, accion="correo.escribir", entidad="contacto", entidad_id=c.id, despues={"asunto": datos.asunto})
    return {"id": envio}
