"""Almacenamiento del comprobante, su CDR y su historial.

Fechas siempre en UTC (columna con zona; en SQLite se guarda como UTC sin zona y se
devuelve con zona UTC). Montos en Numeric, nunca float.
Qué se guarda: XML firmado y CDR (RS 097-2012 art. 25 y página OSE de SUNAT, según
la investigación T-22). El plazo de conservación lo fija el Código Tributario
(art. 87 num. 7: mientras el tributo no esté prescrito): esta rebanada no borra nada.

Enlace con T-14: `organization_id` es la empresa cliente. Cuando el núcleo esté
en main, estas tablas se crean con sus migraciones Alembic y una política RLS
`organization_id = current_setting('app.organization_id')::uuid`, como el resto.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class UTCDateTime(TypeDecorator):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Fecha sin zona horaria: el módulo solo guarda fechas con zona")
        return value.astimezone(UTC)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Base(DeclarativeBase):
    pass


class RegistroComprobante(Base):
    __tablename__ = "fact_comprobantes"
    __table_args__ = (UniqueConstraint("ruc_emisor", "tipo", "serie", "correlativo", name="uq_fact_numero"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    ruc_emisor: Mapped[str] = mapped_column(String(11))
    tipo: Mapped[str] = mapped_column(String(2))
    serie: Mapped[str] = mapped_column(String(4))
    correlativo: Mapped[int] = mapped_column(Integer)
    nombre_archivo: Mapped[str] = mapped_column(String(64))
    moneda: Mapped[str] = mapped_column(String(3))
    importe_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    estado: Mapped[str] = mapped_column(String(32), index=True)
    xml_firmado: Mapped[bytes] = mapped_column(LargeBinary)
    cdr_xml: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    cdr_firma_valida: Mapped[bool | None] = mapped_column(nullable=True)
    codigo_respuesta: Mapped[int | None] = mapped_column(Integer, nullable=True)
    descripcion_respuesta: Mapped[str | None] = mapped_column(Text, nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    emitido_en: Mapped[datetime] = mapped_column(UTCDateTime)
    plazo_envio_hasta: Mapped[datetime] = mapped_column(UTCDateTime)
    intentos: Mapped[int] = mapped_column(Integer, default=0)
    proximo_intento_en: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(UTCDateTime)
    actualizado_en: Mapped[datetime] = mapped_column(UTCDateTime)

    eventos: Mapped[list["EventoComprobante"]] = relationship(
        back_populates="comprobante", order_by="EventoComprobante.id"
    )

    @property
    def numero(self) -> str:
        return f"{self.serie}-{self.correlativo}"


class EventoComprobante(Base):
    """Historial de solo agregado: cada intento, respuesta y cambio de estado."""

    __tablename__ = "fact_eventos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    comprobante_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fact_comprobantes.id"))
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    en: Mapped[datetime] = mapped_column(UTCDateTime)
    tipo: Mapped[str] = mapped_column(String(32))
    detalle: Mapped[str] = mapped_column(Text, default="")

    comprobante: Mapped[RegistroComprobante] = relationship(back_populates="eventos")
