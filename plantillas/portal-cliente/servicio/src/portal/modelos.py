"""Tablas del portal. El esquema real lo define la migración; esto es el mapeo."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from nucleo.modelos import Base
from sqlalchemy import Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column


class Solicitud(Base):
    __tablename__ = "solicitudes"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    cliente_id: Mapped[UUID]
    numero: Mapped[int]
    asunto: Mapped[str] = mapped_column(String(160))
    estado: Mapped[str] = mapped_column(String(20), default="recibida")
    creada_por: Mapped[UUID]
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    actualizada_en: Mapped[datetime] = mapped_column(server_default=func.now())


class Mensaje(Base):
    __tablename__ = "mensajes_solicitud"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    cliente_id: Mapped[UUID]
    solicitud_id: Mapped[UUID]
    autor_id: Mapped[UUID]
    del_equipo: Mapped[bool]
    texto: Mapped[str] = mapped_column(String(4000))
    # clock_timestamp y no now(): dos mensajes de una misma transacción conservan su orden.
    creado_en: Mapped[datetime] = mapped_column(default=func.clock_timestamp())


class Documento(Base):
    __tablename__ = "documentos"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    cliente_id: Mapped[UUID]
    nombre: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[str] = mapped_column(String(100))
    tamano: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    subido_por: Mapped[UUID]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    retirado_en: Mapped[datetime | None]


class Cobro(Base):
    __tablename__ = "cobros"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    cliente_id: Mapped[UUID]
    concepto: Mapped[str] = mapped_column(String(200))
    moneda: Mapped[str] = mapped_column(String(3))
    importe: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    vence_el: Mapped[date]
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    pagado_el: Mapped[date | None]
    referencia: Mapped[str | None] = mapped_column(String(100))
    creado_por: Mapped[UUID]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
