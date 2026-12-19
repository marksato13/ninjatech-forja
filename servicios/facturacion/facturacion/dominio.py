"""Modelo de dominio del comprobante. Montos siempre en Decimal, nunca float."""

import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from .catalogos import AfectacionIGV, TipoComprobante, TipoDocumentoIdentidad

_RE_RUC = re.compile(r"^\d{11}$")
_RE_CORRELATIVO = re.compile(r"^\d{1,8}$")


class ComprobanteInvalido(ValueError):
    """El comprobante no cumple una regla antes de generarse el XML."""


def _a_decimal(valor: object, campo: str) -> Decimal:
    if isinstance(valor, float):
        raise ComprobanteInvalido(f"{campo}: no se aceptan float, usar Decimal o texto")
    try:
        return Decimal(str(valor))
    except Exception as exc:  # noqa: BLE001
        raise ComprobanteInvalido(f"{campo}: valor no numérico") from exc


@dataclass(frozen=True)
class Emisor:
    ruc: str
    razon_social: str
    nombre_comercial: str | None = None
    # Guía factura p. 39: código de establecimiento SUNAT de 4 dígitos;
    # "0000" para el domicilio fiscal.
    codigo_establecimiento: str = "0000"

    def __post_init__(self) -> None:
        if not _RE_RUC.match(self.ruc):
            raise ComprobanteInvalido("RUC del emisor debe tener 11 dígitos")
        if not re.match(r"^\d{4}$", self.codigo_establecimiento):
            raise ComprobanteInvalido("Código de establecimiento debe tener 4 dígitos")
        if not self.razon_social.strip():
            raise ComprobanteInvalido("Razón social del emisor es obligatoria")


@dataclass(frozen=True)
class Adquirente:
    tipo_documento: TipoDocumentoIdentidad
    numero_documento: str
    nombre: str

    def __post_init__(self) -> None:
        if self.tipo_documento == TipoDocumentoIdentidad.RUC and not _RE_RUC.match(self.numero_documento):
            raise ComprobanteInvalido("RUC del adquirente debe tener 11 dígitos")
        if self.tipo_documento == TipoDocumentoIdentidad.DNI and not re.match(r"^\d{8}$", self.numero_documento):
            raise ComprobanteInvalido("DNI del adquirente debe tener 8 dígitos")
        if not self.nombre.strip():
            raise ComprobanteInvalido("Nombre del adquirente es obligatorio")


@dataclass(frozen=True)
class Linea:
    descripcion: str
    cantidad: Decimal
    valor_unitario: Decimal  # sin IGV
    afectacion: AfectacionIGV = AfectacionIGV.GRAVADO
    unidad: str = "NIU"  # Catálogo 03 (UN/ECE rec 20). Verificar unidad con el OSE.
    codigo: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "cantidad", _a_decimal(self.cantidad, "cantidad"))
        object.__setattr__(self, "valor_unitario", _a_decimal(self.valor_unitario, "valor_unitario"))
        if self.cantidad <= 0:
            raise ComprobanteInvalido("La cantidad debe ser mayor que cero")
        if self.valor_unitario < 0:
            raise ComprobanteInvalido("El valor unitario no puede ser negativo")
        if not self.descripcion.strip():
            raise ComprobanteInvalido("La descripción es obligatoria")


@dataclass(frozen=True)
class Comprobante:
    """Factura (01) o boleta (03).

    `organization_id` enlaza con el núcleo de T-14 (empresa cliente dueña del dato).
    `emitido_en` debe venir con zona horaria; se guarda en UTC y la fecha del XML
    se calcula en hora de Lima.
    """

    organization_id: UUID
    tipo: TipoComprobante
    serie: str
    correlativo: str
    emitido_en: datetime
    emisor: Emisor
    adquirente: Adquirente
    lineas: tuple[Linea, ...]
    moneda: str = "PEN"
    leyendas: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.tipo not in (TipoComprobante.FACTURA, TipoComprobante.BOLETA):
            raise ComprobanteInvalido("Esta rebanada solo emite factura y boleta")
        # Guía factura p. 29 y guía boleta p. 21: serie de 4 caracteres que empieza
        # con F (factura) o B (boleta); correlativo de hasta 8 caracteres.
        letra = "F" if self.tipo == TipoComprobante.FACTURA else "B"
        if not re.match(rf"^{letra}[A-Z0-9]{{3}}$", self.serie):
            raise ComprobanteInvalido(
                f"Serie inválida para tipo {self.tipo.value}: 4 caracteres que empiezan con {letra}"
            )
        if not _RE_CORRELATIVO.match(self.correlativo) or int(self.correlativo) < 1:
            raise ComprobanteInvalido("Correlativo: hasta 8 dígitos, desde 1")
        if self.emitido_en.tzinfo is None:
            raise ComprobanteInvalido("emitido_en debe tener zona horaria")
        if not self.lineas:
            raise ComprobanteInvalido("El comprobante necesita al menos una línea")
        if self.tipo == TipoComprobante.FACTURA and self.adquirente.tipo_documento != TipoDocumentoIdentidad.RUC:
            # Guía factura p. 40: el adquirente se identifica por documento; en venta
            # interna la factura va a un RUC. Exportación queda fuera de esta rebanada.
            raise ComprobanteInvalido("La factura de venta interna requiere RUC del adquirente")

    @property
    def numero(self) -> str:
        return f"{self.serie}-{int(self.correlativo)}"
