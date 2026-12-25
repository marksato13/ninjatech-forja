"""Organizaciones (plataforma) y miembros (administrador de cada organización)."""

from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select

from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import (
    NO_ENCONTRADO,
    REAUTENTICACION_REQUERIDA,
    Contexto,
    Identidad,
    Trabajo,
    reautenticacion_vigente,
    requiere,
    requiere_plataforma,
)
from nucleo.auth.roles import ROL_CLIENTE, Permiso
from nucleo.comun.documento import ruc_valido
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, Organizacion, RegistroAuditoria, Usuario
from nucleo.organizaciones.servicio import usuario_por_invitacion

plataforma = APIRouter(prefix="/plataforma", tags=["plataforma"])
miembros = APIRouter(prefix="/miembros", tags=["miembros"])

RolDeEmpresa = Literal["admin", "usuario"]


class NuevaOrganizacion(BaseModel):
    razon_social: str = Field(min_length=2, max_length=200)
    ruc: str
    admin_correo: EmailStr
    admin_nombre: str = Field(min_length=2, max_length=200)

    @field_validator("ruc")
    @classmethod
    def _ruc(cls, v: str) -> str:
        if not ruc_valido(v):
            raise ValueError("RUC inválido")
        return v


class OrganizacionCreada(BaseModel):
    organizacion_id: UUID
    admin_id: UUID
    token_activacion: str | None = Field(
        description="Solo si el administrador es un usuario nuevo. Se muestra una vez."
    )


class Invitacion(BaseModel):
    correo: EmailStr
    nombre: str = Field(min_length=2, max_length=200)
    rol: RolDeEmpresa


class MiembroCreado(BaseModel):
    membresia_id: UUID
    usuario_id: UUID
    token_activacion: str | None


class Miembro(BaseModel):
    membresia_id: UUID
    usuario_id: UUID
    correo: str
    nombre: str
    rol: str
    estado: str


class CambioDeRol(BaseModel):
    rol: RolDeEmpresa


@plataforma.post("/organizaciones", response_model=OrganizacionCreada, status_code=status.HTTP_201_CREATED)
def crear_organizacion(datos: NuevaOrganizacion, ident: Identidad = Depends(requiere_plataforma)) -> OrganizacionCreada:
    # Nombrar al primer admin es asignar un rol: pide reautenticación reciente (V7.5.3).
    if not reautenticacion_vigente(ident.reautenticada_en):
        raise REAUTENTICACION_REQUERIDA
    organizacion_id = uuid4()
    # La transacción fija la empresa nueva: la membresía y la auditoría pasan por RLS como cualquier otra.
    with transaccion(organizacion=organizacion_id, usuario=ident.usuario_id, alcance=EQUIPO) as db:
        if db.scalar(select(Organizacion.id).where(Organizacion.ruc == datos.ruc)) is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una organización con ese RUC")
        db.add(Organizacion(id=organizacion_id, razon_social=datos.razon_social, ruc=datos.ruc, estado="activa"))
        db.flush()
        admin, token = usuario_por_invitacion(db, datos.admin_correo, datos.admin_nombre)
        membresia = Membresia(organization_id=organizacion_id, usuario_id=admin.id, rol="admin", estado="activa")
        db.add(membresia)
        db.flush()
        db.add(
            RegistroAuditoria(
                organization_id=organizacion_id,
                actor_id=ident.usuario_id,
                accion="organizacion.crear",
                entidad="organizacion",
                entidad_id=organizacion_id,
                despues={"razon_social": datos.razon_social, "ruc": datos.ruc, "admin_id": str(admin.id)},
                peticion_id=ident.peticion.peticion_id,
                ip=ident.peticion.ip,
            )
        )
    return OrganizacionCreada(organizacion_id=organizacion_id, admin_id=admin.id, token_activacion=token)


@miembros.get("", response_model=list[Miembro])
def listar_miembros(t: Trabajo = Depends(requiere(Permiso.MIEMBRO_LEER), scope="function")) -> list[Miembro]:
    filas = t.db.execute(
        select(Membresia, Usuario)
        .join(Usuario, Usuario.id == Membresia.usuario_id)
        .where(Membresia.organization_id == t.contexto.organizacion_id)
        .order_by(Usuario.nombre)
    ).all()
    return [
        Miembro(membresia_id=m.id, usuario_id=u.id, correo=u.correo, nombre=u.nombre, rol=m.rol, estado=m.estado)
        for m, u in filas
    ]


@miembros.post("", response_model=MiembroCreado, status_code=status.HTTP_201_CREATED)
def invitar(
    datos: Invitacion, t: Trabajo = Depends(requiere(Permiso.MIEMBRO_INVITAR, reautenticacion=True), scope="function")
) -> MiembroCreado:
    org = t.contexto.organizacion_id
    usuario, token = usuario_por_invitacion(t.db, datos.correo, datos.nombre)
    ya = t.db.scalar(select(Membresia.id).where(Membresia.organization_id == org, Membresia.usuario_id == usuario.id))
    if ya is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese usuario ya es miembro")
    membresia = Membresia(organization_id=org, usuario_id=usuario.id, rol=datos.rol, estado="activa")
    t.db.add(membresia)
    t.db.flush()
    registrar(
        t,
        accion="miembro.invitar",
        entidad="membresia",
        entidad_id=membresia.id,
        despues={"usuario_id": str(usuario.id), "rol": datos.rol},
    )
    return MiembroCreado(membresia_id=membresia.id, usuario_id=usuario.id, token_activacion=token)


def _membresia_de_mi_empresa(t: Trabajo, membresia_id: UUID) -> Membresia:
    m = t.db.scalar(
        select(Membresia)
        .where(Membresia.id == membresia_id, Membresia.organization_id == t.contexto.organizacion_id)
        .with_for_update()
    )
    if m is None:
        raise NO_ENCONTRADO
    return m


def _proteger_ultimo_admin(t: Trabajo, m: Membresia) -> None:
    """La organización nunca se queda sin administrador activo (T-13, sección 8)."""
    if m.rol != "admin" or m.estado != "activa":
        return
    admins = t.db.scalar(
        select(func.count())
        .select_from(Membresia)
        .where(
            Membresia.organization_id == t.contexto.organizacion_id,
            Membresia.rol == "admin",
            Membresia.estado == "activa",
        )
    )
    if admins <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Es el último administrador de la organización")


def _no_a_si_mismo(ctx: Contexto, m: Membresia) -> None:
    if m.usuario_id == ctx.usuario_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "No puede cambiar su propia membresía")


@miembros.patch("/{membresia_id}/rol", response_model=Miembro)
def cambiar_rol(
    membresia_id: UUID,
    datos: CambioDeRol,
    t: Trabajo = Depends(requiere(Permiso.MIEMBRO_CAMBIAR_ROL, reautenticacion=True), scope="function"),
) -> Miembro:
    m = _membresia_de_mi_empresa(t, membresia_id)
    _no_a_si_mismo(t.contexto, m)
    if m.rol == ROL_CLIENTE:
        # Pasar a alguien externo al equipo le abriría los datos de todos los clientes.
        raise HTTPException(status.HTTP_409_CONFLICT, "Una persona cliente no puede pasar al equipo")
    if datos.rol != "admin":
        _proteger_ultimo_admin(t, m)
    antes = m.rol
    m.rol = datos.rol
    t.db.flush()
    registrar(
        t,
        accion="miembro.cambiar_rol",
        entidad="membresia",
        entidad_id=m.id,
        antes={"rol": antes},
        despues={"rol": m.rol},
    )
    u = t.db.get(Usuario, m.usuario_id)
    return Miembro(membresia_id=m.id, usuario_id=u.id, correo=u.correo, nombre=u.nombre, rol=m.rol, estado=m.estado)


@miembros.post("/{membresia_id}/desactivar", response_model=Miembro)
def desactivar(
    membresia_id: UUID,
    t: Trabajo = Depends(requiere(Permiso.MIEMBRO_DESACTIVAR, reautenticacion=True), scope="function"),
) -> Miembro:
    """Rige en la petición siguiente del afectado: la guardia lee la membresía cada vez."""
    m = _membresia_de_mi_empresa(t, membresia_id)
    _no_a_si_mismo(t.contexto, m)
    _proteger_ultimo_admin(t, m)
    m.estado = "desactivada"
    t.db.flush()
    registrar(
        t,
        accion="miembro.desactivar",
        entidad="membresia",
        entidad_id=m.id,
        antes={"estado": "activa"},
        despues={"estado": m.estado},
    )
    u = t.db.get(Usuario, m.usuario_id)
    return Miembro(membresia_id=m.id, usuario_id=u.id, correo=u.correo, nombre=u.nombre, rol=m.rol, estado=m.estado)
