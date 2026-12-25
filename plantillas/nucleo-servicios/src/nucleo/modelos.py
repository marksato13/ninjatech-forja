"""Tablas del núcleo. El esquema real lo define la migración; esto es el mapeo."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), UUID: PgUUID(as_uuid=True)}


class Organizacion(Base):
    __tablename__ = "organizaciones"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    razon_social: Mapped[str] = mapped_column(String(200))
    ruc: Mapped[str] = mapped_column(String(11), unique=True)
    estado: Mapped[str] = mapped_column(String(20))
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    correo: Mapped[str] = mapped_column(String(320), unique=True)
    nombre: Mapped[str] = mapped_column(String(200))
    clave_hash: Mapped[str | None] = mapped_column(Text)
    mfa_secreto_cifrado: Mapped[str | None] = mapped_column(Text)
    mfa_ultimo_paso: Mapped[int | None] = mapped_column(Integer)
    mfa_secreto_pendiente: Mapped[str | None] = mapped_column(Text)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, default=0)
    bloqueado_hasta: Mapped[datetime | None]
    rol_plataforma: Mapped[str | None] = mapped_column(String(40))
    estado: Mapped[str] = mapped_column(String(20))
    activacion_hash: Mapped[str | None] = mapped_column(String(64))
    activacion_vence_en: Mapped[datetime | None]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())


class Membresia(Base):
    __tablename__ = "membresias"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizaciones.id"))
    usuario_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    rol: Mapped[str] = mapped_column(String(40))
    # Solo con rol `cliente`: a qué cliente pertenece esta persona.
    cliente_id: Mapped[UUID | None]
    estado: Mapped[str] = mapped_column(String(20))
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())


class SesionUsuario(Base):
    __tablename__ = "sesiones"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    vence_en: Mapped[datetime]
    revocada_en: Mapped[datetime | None]
    ultima_actividad: Mapped[datetime] = mapped_column(server_default=func.now())
    reautenticada_en: Mapped[datetime | None]


class TokenRefresco(Base):
    __tablename__ = "tokens_refresco"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    sesion_id: Mapped[UUID] = mapped_column(ForeignKey("sesiones.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    usado_en: Mapped[datetime | None]


class Cliente(Base):
    __tablename__ = "clientes"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizaciones.id"))
    ruc: Mapped[str] = mapped_column(String(11))
    razon_social: Mapped[str] = mapped_column(String(200))
    creado_por: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())


class RegistroAuditoria(Base):
    __tablename__ = "auditoria"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizaciones.id"))
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    modo_soporte: Mapped[bool] = mapped_column(default=False)
    accion: Mapped[str] = mapped_column(String(80))
    entidad: Mapped[str] = mapped_column(String(80))
    entidad_id: Mapped[UUID]
    antes: Mapped[dict | None] = mapped_column(JSONB)
    despues: Mapped[dict | None] = mapped_column(JSONB)
    peticion_id: Mapped[str] = mapped_column(String(64))
    ip: Mapped[str | None] = mapped_column(String(64))
    ocurrido_en: Mapped[datetime] = mapped_column(server_default=func.now())
