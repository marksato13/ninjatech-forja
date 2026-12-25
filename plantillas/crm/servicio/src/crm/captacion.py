"""Entradas de interesados: el formulario de una web deja aquí su contacto.

`POST /captacion` es la única ruta sin sesión. La llama el servidor de esa web con el
token de su entrada, nunca el navegador del visitante. El token lleva la empresa para
poder fijar el aislamiento antes de leer nada.
"""

import hashlib
import re
import secrets
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from nucleo.auditoria.bitacora import registrar_evento
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.entrada import Entrada
from nucleo.comun.peticion import datos_de_peticion
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Organizacion
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from crm.comun import Obra, anotar
from crm.contactos import DatosDeContacto, bloquear_correo
from crm.modelos import Contacto, Fuente, Oportunidad
from crm.oportunidades import abrir
from crm.permisos import PermisoCrm

router = APIRouter(prefix="/crm/fuentes", tags=["captación"])
publico = APIRouter(tags=["captación"])

_TOKEN = re.compile(r"Bearer crm_([0-9a-f]{32})_([A-Za-z0-9_-]{43})")
RECHAZO = HTTPException(status.HTTP_401_UNAUTHORIZED, "Token no válido")


class Interesado(DatosDeContacto):
    mensaje: str = Field(default="", max_length=4000)


class NuevaFuente(Entrada):
    nombre: str = Field(min_length=2, max_length=80)


class FuenteSalida(BaseModel):
    id: UUID
    nombre: str
    creada_en: datetime
    ultimo_uso: datetime | None
    cerrada: bool


class FuenteCreada(BaseModel):
    id: UUID
    token: str  # se muestra una vez: en la base solo queda su huella


def _huella(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.get("", response_model=list[FuenteSalida])
def listar(t: Trabajo = Depends(requiere(PermisoCrm.CAPTACION_GESTIONAR), scope="function")) -> list[FuenteSalida]:
    return [
        FuenteSalida(
            id=f.id, nombre=f.nombre, creada_en=f.creada_en, ultimo_uso=f.ultimo_uso, cerrada=f.cerrada_en is not None
        )
        for f in t.db.scalars(select(Fuente).order_by(Fuente.cerrada_en.is_not(None), Fuente.creada_en.desc()))
    ]


@router.post("", response_model=FuenteCreada, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevaFuente, t: Trabajo = Depends(requiere(PermisoCrm.CAPTACION_GESTIONAR), scope="function")
) -> FuenteCreada:
    org, secreto = t.contexto.organizacion_id, secrets.token_urlsafe(32)
    f = Fuente(
        id=uuid4(),
        organization_id=org,
        nombre=datos.nombre,
        token_hash=_huella(secreto),
        creada_por=t.contexto.usuario_id,
    )
    t.db.add(f)
    t.db.flush()
    registrar(t, accion="fuente.crear", entidad="fuente", entidad_id=f.id, despues={"nombre": f.nombre})
    return FuenteCreada(id=f.id, token=f"crm_{org.hex}_{secreto}")


@router.post("/{fuente_id}/cerrar", status_code=status.HTTP_204_NO_CONTENT)
def cerrar(fuente_id: UUID, t: Trabajo = Depends(requiere(PermisoCrm.CAPTACION_GESTIONAR), scope="function")) -> None:
    f = t.db.scalar(select(Fuente).where(Fuente.id == fuente_id).with_for_update())
    if f is None:
        raise NO_ENCONTRADO
    if f.cerrada_en is None:
        f.cerrada_en = func.now()
        t.db.flush()
        registrar(t, accion="fuente.cerrar", entidad="fuente", entidad_id=f.id)


@publico.post("/captacion", status_code=status.HTTP_202_ACCEPTED)
def captar(
    datos: Interesado, request: Request, authorization: Annotated[str, Header(max_length=200)] = ""
) -> dict[str, bool]:
    peticion = datos_de_peticion(request)
    partes = _TOKEN.fullmatch(authorization)
    if partes is None:
        registrar_evento("captacion", "negado", peticion)
        raise RECHAZO
    org = UUID(partes[1])
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        fuente = db.scalar(
            select(Fuente)
            .join(Organizacion, Organizacion.id == Fuente.organization_id)
            .where(
                Fuente.token_hash == _huella(partes[2]), Fuente.cerrada_en.is_(None), Organizacion.estado == "activa"
            )
        )
        if fuente is not None:
            fuente.ultimo_uso = func.now()
            _recibir(Obra(db, org, None), fuente.nombre, datos)
    if fuente is None:
        registrar_evento("captacion", "negado", peticion)
        raise RECHAZO
    # Siempre lo mismo: no se dice si ya era un contacto.
    return {"recibido": True}


def _recibir(o: Obra, origen: str, datos: Interesado) -> None:
    """Si ya se le conoce, no se tocan sus datos ni se abre otra venta: se suma a su historia."""
    contacto = _conocido(o, datos)
    if contacto is None:
        contacto = Contacto(id=uuid4(), organization_id=o.org, origen=origen, **datos.model_dump(exclude={"mensaje"}))
        o.db.add(contacto)
        o.db.flush()
    abierta = o.db.scalar(
        select(Oportunidad)
        .where(Oportunidad.contacto_id == contacto.id, Oportunidad.estado == "abierta")
        .order_by(Oportunidad.creada_en.desc())
        .limit(1)
    )
    if abierta is None:
        abierta = abrir(o, contacto, f"Interés de {datos.empresa or datos.nombre}"[:160], responsable=None)
    lineas = [f"Llegó por «{origen}»", datos.mensaje]
    # Lo que escribió se guarda tal cual, por si no coincide con lo que ya se tenía.
    lineas += [f"{k}: {v}" for k, v in datos.model_dump(exclude={"mensaje"}).items() if v]
    anotar(o, "interesado", "\n".join(x for x in lineas if x), contacto=contacto.id, oportunidad=abierta.id)


def _conocido(o: Obra, datos: Interesado) -> Contacto | None:
    clave = datos.correo or re.sub(r"\D", "", datos.telefono or "")[-9:]
    bloquear_correo(o.db, o.org, clave)
    if datos.correo:
        return o.db.scalar(select(Contacto).where(Contacto.correo == datos.correo))
    numero = func.right(func.regexp_replace(Contacto.telefono, r"\D", "", "g"), 9)
    return o.db.scalar(select(Contacto).where(numero == clave).order_by(Contacto.creado_en).limit(1))
