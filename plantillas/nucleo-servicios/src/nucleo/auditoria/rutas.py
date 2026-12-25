"""Lectura de la auditoría de la propia organización (admin)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select

from nucleo.auth.guardia import Trabajo, requiere
from nucleo.auth.roles import Permiso
from nucleo.modelos import RegistroAuditoria

router = APIRouter(prefix="/auditoria", tags=["auditoría"])


class Registro(BaseModel):
    id: UUID
    actor_id: UUID
    modo_soporte: bool
    accion: str
    entidad: str
    entidad_id: UUID
    antes: dict | None
    despues: dict | None
    peticion_id: str
    ocurrido_en: datetime


@router.get("", response_model=list[Registro])
def listar(
    limite: int = Query(default=100, ge=1, le=500),
    t: Trabajo = Depends(requiere(Permiso.AUDITORIA_LEER), scope="function"),
) -> list[Registro]:
    filas = t.db.scalars(
        select(RegistroAuditoria)
        .where(RegistroAuditoria.organization_id == t.contexto.organizacion_id)
        .order_by(RegistroAuditoria.ocurrido_en.desc())
        .limit(limite)
    )
    return [Registro.model_validate(r, from_attributes=True) for r in filas]
