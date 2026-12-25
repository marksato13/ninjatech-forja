"""Rebanada de ejemplo: «crear cliente» de punta a punta (04-INGENIERIA-TRANSVERSAL, §5).

El filtro por organización está en el código Y en la base (RLS). La prueba
`test_rls_sin_filtro_en_el_codigo` demuestra que la base sola ya aísla.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select

from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.auth.roles import Permiso
from nucleo.comun.documento import ruc_valido
from nucleo.modelos import Cliente

router = APIRouter(prefix="/clientes", tags=["clientes"])


class NuevoCliente(BaseModel):
    # Solo los campos permitidos (V15.3.3): organization_id, creado_por y fechas
    # nunca llegan del cuerpo de la petición.
    model_config = {"extra": "forbid"}

    ruc: str
    razon_social: str = Field(min_length=2, max_length=200)

    @field_validator("ruc")
    @classmethod
    def _ruc(cls, v: str) -> str:
        if not ruc_valido(v):
            raise ValueError("RUC inválido")
        return v


class ClienteSalida(BaseModel):
    id: UUID
    ruc: str
    razon_social: str
    creado_en: datetime


def _salida(c: Cliente) -> ClienteSalida:
    return ClienteSalida(id=c.id, ruc=c.ruc, razon_social=c.razon_social, creado_en=c.creado_en)


@router.get("", response_model=list[ClienteSalida])
def listar(t: Trabajo = Depends(requiere(Permiso.CLIENTE_LEER), scope="function")) -> list[ClienteSalida]:
    filas = t.db.scalars(
        select(Cliente).where(Cliente.organization_id == t.contexto.organizacion_id).order_by(Cliente.razon_social)
    )
    return [_salida(c) for c in filas]


@router.get("/{cliente_id}", response_model=ClienteSalida)
def ver(cliente_id: UUID, t: Trabajo = Depends(requiere(Permiso.CLIENTE_LEER), scope="function")) -> ClienteSalida:
    c = t.db.scalar(
        select(Cliente).where(Cliente.id == cliente_id, Cliente.organization_id == t.contexto.organizacion_id)
    )
    if c is None:
        raise NO_ENCONTRADO  # ajeno o inexistente: lo mismo
    return _salida(c)


@router.post("", response_model=ClienteSalida, status_code=status.HTTP_201_CREATED)
def crear(
    datos: NuevoCliente, t: Trabajo = Depends(requiere(Permiso.CLIENTE_CREAR), scope="function")
) -> ClienteSalida:
    org = t.contexto.organizacion_id
    if t.db.scalar(select(Cliente.id).where(Cliente.organization_id == org, Cliente.ruc == datos.ruc)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un cliente con ese RUC")
    c = Cliente(organization_id=org, ruc=datos.ruc, razon_social=datos.razon_social, creado_por=t.contexto.usuario_id)
    t.db.add(c)
    t.db.flush()
    registrar(
        t,
        accion="cliente.crear",
        entidad="cliente",
        entidad_id=c.id,
        despues={"ruc": c.ruc, "razon_social": c.razon_social},
    )
    return _salida(c)
