"""Rutas FastAPI del módulo. Se montan en la app del núcleo con include_router."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .almacen import RegistroComprobante
from .catalogos import AfectacionIGV, TipoComprobante, TipoDocumentoIdentidad
from .dominio import Adquirente, Comprobante, ComprobanteInvalido, Linea
from .nucleo import ContextoFacturacion, contexto_facturacion
from .servicio import ServicioFacturacion

# Montos como texto en el JSON: así nunca pasan por float.
Monto = Annotated[str, Field(pattern=r"^\d{1,12}(\.\d{1,10})?$")]


class LineaEntrada(BaseModel):
    descripcion: str = Field(min_length=1, max_length=500)
    cantidad: Monto
    valor_unitario: Monto
    afectacion: AfectacionIGV = AfectacionIGV.GRAVADO
    unidad: str = Field(default="NIU", max_length=3)
    codigo: str | None = Field(default=None, max_length=30)


class AdquirenteEntrada(BaseModel):
    tipo_documento: TipoDocumentoIdentidad
    numero_documento: str = Field(min_length=1, max_length=15)
    nombre: str = Field(min_length=1, max_length=1500)


class ComprobanteEntrada(BaseModel):
    tipo: TipoComprobante
    serie: str = Field(min_length=4, max_length=4)
    adquirente: AdquirenteEntrada
    lineas: list[LineaEntrada] = Field(min_length=1, max_length=500)


class ComprobanteSalida(BaseModel):
    id: UUID
    numero: str
    tipo: str
    estado: str
    importe_total: Decimal
    moneda: str
    codigo_respuesta: int | None
    descripcion_respuesta: str | None
    emitido_en: datetime
    plazo_envio_hasta: datetime


def _salida(r: RegistroComprobante) -> ComprobanteSalida:
    return ComprobanteSalida(
        id=r.id,
        numero=r.numero,
        tipo=r.tipo,
        estado=r.estado,
        importe_total=r.importe_total,
        moneda=r.moneda,
        codigo_respuesta=r.codigo_respuesta,
        descripcion_respuesta=r.descripcion_respuesta,
        emitido_en=r.emitido_en,
        plazo_envio_hasta=r.plazo_envio_hasta,
    )


def crear_router(servicio: ServicioFacturacion) -> APIRouter:
    router = APIRouter(prefix="/facturacion", tags=["facturacion"])

    @router.post("/comprobantes", status_code=status.HTTP_201_CREATED)
    def emitir(
        entrada: ComprobanteEntrada,
        ctx: ContextoFacturacion = Depends(contexto_facturacion),
    ) -> ComprobanteSalida:
        correlativo = servicio.siguiente_correlativo(ctx.sesion, ctx.emisor.ruc, entrada.tipo.value, entrada.serie)
        try:
            comprobante = Comprobante(
                organization_id=ctx.organization_id,
                tipo=entrada.tipo,
                serie=entrada.serie,
                correlativo=str(correlativo),
                emitido_en=servicio.reloj().astimezone(UTC),
                emisor=ctx.emisor,
                adquirente=Adquirente(**entrada.adquirente.model_dump()),
                lineas=tuple(
                    Linea(
                        descripcion=ln.descripcion,
                        cantidad=Decimal(ln.cantidad),
                        valor_unitario=Decimal(ln.valor_unitario),
                        afectacion=ln.afectacion,
                        unidad=ln.unidad,
                        codigo=ln.codigo,
                    )
                    for ln in entrada.lineas
                ),
            )
        except ComprobanteInvalido as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
        try:
            registro = servicio.emitir(ctx.sesion, comprobante)
        except IntegrityError as exc:
            ctx.sesion.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "Número ya usado, reintentar") from exc
        return _salida(registro)

    @router.get("/comprobantes/{comprobante_id}")
    def consultar(
        comprobante_id: UUID,
        ctx: ContextoFacturacion = Depends(contexto_facturacion),
    ) -> ComprobanteSalida:
        registro = ctx.sesion.scalar(
            select(RegistroComprobante).where(
                RegistroComprobante.id == comprobante_id,
                # Filtro explícito además de RLS: un comprobante ajeno da 404 (matriz T-31).
                RegistroComprobante.organization_id == ctx.organization_id,
            )
        )
        if registro is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado")
        return _salida(registro)

    return router
