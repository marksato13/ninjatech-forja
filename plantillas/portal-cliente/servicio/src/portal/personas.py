"""Quién puede entrar por cada cliente."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import Trabajo, requiere
from nucleo.auth.roles import ROL_CLIENTE
from nucleo.modelos import Membresia, Usuario
from nucleo.organizaciones.servicio import usuario_por_invitacion
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select

from portal.comun import Entrada, cliente_destino
from portal.permisos import PermisoPortal

router = APIRouter(prefix="/portal/clientes/{cliente_id}/personas", tags=["personas"])


class NuevaPersona(Entrada):
    correo: EmailStr
    nombre: str = Field(min_length=2, max_length=200)


class Persona(BaseModel):
    membresia_id: UUID
    nombre: str
    correo: str
    # invitada, activa o desactivada
    estado: str


class PersonaCreada(Persona):
    token_activacion: str | None = Field(description="Solo si es una cuenta nueva. Se muestra una vez.")


def _persona(m: Membresia, u: Usuario) -> dict:
    estado = "desactivada" if m.estado != "activa" else "invitada" if u.estado == "pendiente" else "activa"
    return {"membresia_id": m.id, "nombre": u.nombre, "correo": u.correo, "estado": estado}


@router.get("", response_model=list[Persona])
def listar(
    cliente_id: UUID, t: Trabajo = Depends(requiere(PermisoPortal.PERSONA_GESTIONAR), scope="function")
) -> list[Persona]:
    cliente_destino(t, cliente_id)
    filas = t.db.execute(
        select(Membresia, Usuario)
        .join(Usuario, Usuario.id == Membresia.usuario_id)
        .where(Membresia.organization_id == t.contexto.organizacion_id, Membresia.cliente_id == cliente_id)
        .order_by(Usuario.nombre)
    )
    return [Persona(**_persona(m, u)) for m, u in filas]


@router.post("", response_model=PersonaCreada, status_code=status.HTTP_201_CREATED)
def invitar(
    cliente_id: UUID,
    datos: NuevaPersona,
    t: Trabajo = Depends(requiere(PermisoPortal.PERSONA_GESTIONAR, reautenticacion=True), scope="function"),
) -> PersonaCreada:
    cliente_destino(t, cliente_id)
    org = t.contexto.organizacion_id
    usuario, token = usuario_por_invitacion(t.db, datos.correo, datos.nombre)
    if t.db.scalar(select(Membresia.id).where(Membresia.organization_id == org, Membresia.usuario_id == usuario.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya tiene acceso")
    m = Membresia(organization_id=org, usuario_id=usuario.id, rol=ROL_CLIENTE, cliente_id=cliente_id, estado="activa")
    t.db.add(m)
    t.db.flush()
    registrar(
        t,
        accion="persona.invitar",
        entidad="membresia",
        entidad_id=m.id,
        despues={"usuario_id": str(usuario.id), "cliente_id": str(cliente_id)},
    )
    return PersonaCreada(**_persona(m, usuario), token_activacion=token)
