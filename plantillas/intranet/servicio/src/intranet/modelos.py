"""Tablas de la intranet. El esquema real lo define la migración; esto es el mapeo."""

from datetime import date, datetime
from uuid import UUID, uuid4

from nucleo.modelos import Base
from sqlalchemy import String, Text, func
from sqlalchemy.orm import Mapped, mapped_column


class IdentidadExterna(Base):
    """Con qué cuenta del directorio de la empresa entra cada usuario."""

    __tablename__ = "identidades"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID]
    emisor: Mapped[str] = mapped_column(String(255))
    sujeto: Mapped[str] = mapped_column(String(255))


class Ficha(Base):
    __tablename__ = "fichas"
    organization_id: Mapped[UUID] = mapped_column(primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(primary_key=True)
    area: Mapped[str | None] = mapped_column(String(80))
    cargo: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(40))
    jefe_id: Mapped[UUID | None]


class Documento(Base):
    __tablename__ = "documentos"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    titulo: Mapped[str] = mapped_column(String(200))
    creado_por: Mapped[UUID]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    retirado_en: Mapped[datetime | None]


class Version(Base):
    __tablename__ = "versiones_documento"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    documento_id: Mapped[UUID]
    numero: Mapped[int]
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    nombre: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[str] = mapped_column(String(100))
    tamano: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    subida_por: Mapped[UUID]
    subida_en: Mapped[datetime] = mapped_column(server_default=func.now())
    resuelta_por: Mapped[UUID | None]
    resuelta_en: Mapped[datetime | None]
    motivo: Mapped[str | None] = mapped_column(String(1000))


class Tramite(Base):
    __tablename__ = "tramites"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    flujo: Mapped[str] = mapped_column(String(40))
    nombre_flujo: Mapped[str] = mapped_column(String(80))
    asunto: Mapped[str] = mapped_column(String(160))
    detalle: Mapped[str] = mapped_column(Text)
    solicitante_id: Mapped[UUID]
    estado: Mapped[str] = mapped_column(String(20), default="en_curso")
    paso_actual: Mapped[int] = mapped_column(default=1)
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    cerrado_en: Mapped[datetime | None]


class PasoTramite(Base):
    __tablename__ = "pasos_tramite"
    organization_id: Mapped[UUID]
    tramite_id: Mapped[UUID] = mapped_column(primary_key=True)
    orden: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80))
    tipo: Mapped[str] = mapped_column(String(10))
    aprobador_id: Mapped[UUID | None]
    area: Mapped[str | None] = mapped_column(String(80))
    dias: Mapped[int]
    vence_el: Mapped[date | None]
    decision: Mapped[str | None] = mapped_column(String(20))
    comentario: Mapped[str | None] = mapped_column(String(1000))
    decidido_por: Mapped[UUID | None]
    decidido_en: Mapped[datetime | None]


class Comunicado(Base):
    __tablename__ = "comunicados"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    titulo: Mapped[str] = mapped_column(String(160))
    texto: Mapped[str] = mapped_column(Text)
    area: Mapped[str | None] = mapped_column(String(80))
    pide_confirmar: Mapped[bool]
    autor_id: Mapped[UUID]
    publicado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    retirado_en: Mapped[datetime | None]


class Lectura(Base):
    __tablename__ = "lecturas_comunicado"
    organization_id: Mapped[UUID]
    comunicado_id: Mapped[UUID] = mapped_column(primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(primary_key=True)
    confirmado_en: Mapped[datetime] = mapped_column(server_default=func.now())
