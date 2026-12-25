"""Tablas del CRM. El esquema real lo define la migración; esto es el mapeo."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from nucleo.modelos import Base
from sqlalchemy import Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column


class Fuente(Base):
    __tablename__ = "fuentes"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    nombre: Mapped[str] = mapped_column(String(80))
    token_hash: Mapped[str] = mapped_column(String(64))
    creada_por: Mapped[UUID]
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    ultimo_uso: Mapped[datetime | None]
    cerrada_en: Mapped[datetime | None]


class Contacto(Base):
    __tablename__ = "contactos"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    nombre: Mapped[str] = mapped_column(String(200))
    empresa: Mapped[str | None] = mapped_column(String(200))
    correo: Mapped[str | None] = mapped_column(String(320))
    telefono: Mapped[str | None] = mapped_column(String(40))
    origen: Mapped[str] = mapped_column(String(80))
    no_escribir: Mapped[bool] = mapped_column(default=False)
    # Nulo si llegó por una entrada de interesados.
    creado_por: Mapped[UUID | None]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())


class Oportunidad(Base):
    __tablename__ = "oportunidades"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    contacto_id: Mapped[UUID]
    titulo: Mapped[str] = mapped_column(String(160))
    etapa: Mapped[str] = mapped_column(String(40))
    etapa_desde: Mapped[datetime] = mapped_column(server_default=func.now())
    estado: Mapped[str] = mapped_column(String(20), default="abierta")
    responsable_id: Mapped[UUID | None]
    moneda: Mapped[str] = mapped_column(String(3), default="PEN")
    importe: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    cierre_previsto: Mapped[date | None]
    motivo_perdida: Mapped[str | None] = mapped_column(String(200))
    creada_por: Mapped[UUID | None]
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    cerrada_en: Mapped[datetime | None]


class Tarea(Base):
    __tablename__ = "tareas"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    contacto_id: Mapped[UUID]
    oportunidad_id: Mapped[UUID | None]
    titulo: Mapped[str] = mapped_column(String(160))
    vence_el: Mapped[date]
    # Nulo mientras la oportunidad no tenga responsable.
    responsable_id: Mapped[UUID | None]
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    # La creó una etapa: al pasar a la siguiente deja de hacer falta. Las escritas a mano se quedan.
    del_embudo: Mapped[bool] = mapped_column(default=False)
    hecha_en: Mapped[datetime | None]
    anulada_en: Mapped[datetime | None]


class Envio(Base):
    """La cola. Lo que sale hacia otro sistema espera aquí y lo manda `crm.trabajador`."""

    __tablename__ = "envios"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    canal: Mapped[str] = mapped_column(String(20))
    # Con contacto es un correo a un interesado; sin él, un aviso interno.
    contacto_id: Mapped[UUID | None]
    destino: Mapped[str] = mapped_column(String(320))
    responder_a: Mapped[str | None] = mapped_column(String(320))
    asunto: Mapped[str] = mapped_column(String(160))
    cuerpo: Mapped[str] = mapped_column(String(10000))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    intentos: Mapped[int] = mapped_column(default=0)
    proximo_en: Mapped[datetime] = mapped_column(server_default=func.now())
    ultimo_error: Mapped[str | None] = mapped_column(String(300))
    creado_por: Mapped[UUID | None]
    creado_en: Mapped[datetime] = mapped_column(server_default=func.now())
    terminado_en: Mapped[datetime | None]


class Actividad(Base):
    """La historia de un contacto. Solo se añade: ni la aplicación puede cambiarla."""

    __tablename__ = "actividades"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID]
    contacto_id: Mapped[UUID]
    oportunidad_id: Mapped[UUID | None]
    envio_id: Mapped[UUID | None]
    tipo: Mapped[str] = mapped_column(String(20))
    texto: Mapped[str] = mapped_column(String(10000))
    autor_id: Mapped[UUID | None]
    # clock_timestamp y no now(): dos hechos de una misma transacción conservan su orden.
    ocurrida_en: Mapped[datetime] = mapped_column(default=func.clock_timestamp())
