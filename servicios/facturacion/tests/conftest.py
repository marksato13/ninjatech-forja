"""Fixtures. Los certificados se generan en cada corrida: nunca hay uno real en el repo.
El RUC 20000000001 es ficticio."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from facturacion.almacen import Base
from facturacion.catalogos import TipoComprobante, TipoDocumentoIdentidad
from facturacion.dominio import Adquirente, Comprobante, Emisor, Linea
from facturacion.firma import CertificadoFirma, FirmanteXMLDSig
from facturacion.ose.falso import OSEFalso
from facturacion.servicio import ServicioFacturacion

RUC_PRUEBA = "20000000001"
ORG = uuid.UUID("00000000-0000-0000-0000-0000000000a1")
ORG_OTRA = uuid.UUID("00000000-0000-0000-0000-0000000000b2")


def generar_certificado(nombre: str, ou: str, bits: int = 2048) -> tuple[bytes, bytes]:
    clave = rsa.generate_private_key(public_exponent=65537, key_size=bits)
    sujeto = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, nombre),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, ou),
            x509.NameAttribute(NameOID.COUNTRY_NAME, "PE"),
        ]
    )
    ahora = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(sujeto)
        .issuer_name(sujeto)
        .public_key(clave.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(ahora - timedelta(days=1))
        .not_valid_after(ahora + timedelta(days=30))
        .sign(clave, hashes.SHA256())
    )
    return (
        cert.public_bytes(serialization.Encoding.PEM),
        clave.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    )


@pytest.fixture(scope="session")
def pem_emisor() -> tuple[bytes, bytes]:
    return generar_certificado("EMISOR DE PRUEBA", RUC_PRUEBA)


@pytest.fixture(scope="session")
def firmante(pem_emisor) -> FirmanteXMLDSig:
    return FirmanteXMLDSig(CertificadoFirma.desde_pem(*pem_emisor), algoritmo="sha256")


@pytest.fixture(scope="session")
def firmante_ose() -> FirmanteXMLDSig:
    return FirmanteXMLDSig(CertificadoFirma.desde_pem(*generar_certificado("OSE FALSO", "OSE")))


@pytest.fixture
def ose(firmante_ose) -> OSEFalso:
    return OSEFalso(firmante_cdr=firmante_ose)


class Reloj:
    def __init__(self, inicio: datetime):
        self.ahora = inicio

    def __call__(self) -> datetime:
        return self.ahora

    def avanzar(self, **kwargs) -> None:
        self.ahora += timedelta(**kwargs)


@pytest.fixture
def reloj() -> Reloj:
    # 19 dic 2026, 10:00 en Lima (UTC-5).
    return Reloj(datetime(2026, 12, 19, 15, 0, tzinfo=UTC))


@pytest.fixture
def motor():
    motor = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(motor)
    return motor


@pytest.fixture
def sesion(motor):
    with Session(motor) as s:
        yield s


@pytest.fixture
def servicio(firmante, ose, reloj) -> ServicioFacturacion:
    return ServicioFacturacion(firmante, ose, reloj=reloj)


@pytest.fixture
def emisor() -> Emisor:
    return Emisor(ruc=RUC_PRUEBA, razon_social="EMPRESA DE PRUEBA S.A.C.", nombre_comercial="Prueba")


def hacer_factura(emisor, reloj, correlativo="1", lineas=None) -> Comprobante:
    return Comprobante(
        organization_id=ORG,
        tipo=TipoComprobante.FACTURA,
        serie="F001",
        correlativo=correlativo,
        emitido_en=reloj(),
        emisor=emisor,
        adquirente=Adquirente(TipoDocumentoIdentidad.RUC, "20000000002", "CLIENTE DE PRUEBA S.R.L."),
        lineas=lineas
        or (
            Linea("Servicio de soporte mensual", Decimal("1"), Decimal("100.00")),
            Linea("Licencia", Decimal("2"), Decimal("50.505")),
        ),
    )


def hacer_boleta(emisor, reloj, correlativo="1") -> Comprobante:
    return Comprobante(
        organization_id=ORG,
        tipo=TipoComprobante.BOLETA,
        serie="B001",
        correlativo=correlativo,
        emitido_en=reloj(),
        emisor=emisor,
        adquirente=Adquirente(TipoDocumentoIdentidad.DNI, "00000001", "CONSUMIDOR DE PRUEBA"),
        lineas=(Linea("Producto", Decimal("3"), Decimal("10.00")),),
    )
