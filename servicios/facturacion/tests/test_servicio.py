import json
from datetime import UTC, datetime

from conftest import hacer_boleta, hacer_factura

from facturacion.cdr import EstadoComprobante
from facturacion.config import ConfigFacturacion
from facturacion.firma import verificar_firma
from facturacion.ose.falso import Comportamiento
from facturacion.servicio import ServicioFacturacion, plazo_envio


def test_factura_aceptada_de_punta_a_punta(servicio, sesion, ose, emisor, reloj):
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.ACEPTADO
    assert r.codigo_respuesta == 0
    assert r.cdr_firma_valida is True
    assert ose.recibidos[0].firma_valida is True
    assert ose.recibidos[0].nombre_zip == "20000000001-01-F001-1.zip"
    assert verificar_firma(r.xml_firmado)
    assert [e.tipo for e in r.eventos] == ["firmado", "aceptado"]
    assert r.emitido_en.tzinfo is not None and r.emitido_en.utcoffset().total_seconds() == 0
    assert b"DOSCIENTOS TREINTA Y SIETE CON 19/100 SOLES" in r.xml_firmado


def test_observaciones(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(notas=("4000-Observacion de prueba",)))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.ACEPTADO_CON_OBSERVACIONES
    assert json.loads(r.observaciones)[0]["codigo"] == "4000"


def test_rechazo_no_se_reintenta(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(codigo=2000, descripcion="Rechazo de prueba"))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.RECHAZADO
    assert r.proximo_intento_en is None
    reloj.avanzar(hours=1)
    assert servicio.reenviar_pendientes(sesion) == []


def test_error_de_formato_sin_cdr(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(tipo="excepcion", codigo=1000, descripcion="Formato de prueba"))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.ERROR_FORMATO
    assert r.cdr_xml is None


def test_ose_caido_se_reenvia_dentro_del_plazo(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(tipo="caer"))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.PENDIENTE_REENVIO
    assert r.xml_firmado  # guardado aunque no hubo respuesta
    # Todavía no toca reintentar.
    assert servicio.reenviar_pendientes(sesion) == []
    reloj.avanzar(minutes=3)
    servicio.reenviar_pendientes(sesion)
    assert r.estado == EstadoComprobante.ACEPTADO
    assert r.intentos == 2
    assert ose.consultas == 1  # consultó antes de reenviar


def test_excepcion_del_ose_se_reenvia(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(tipo="excepcion", codigo=100, descripcion="Excepción de prueba"))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.PENDIENTE_REENVIO
    reloj.avanzar(minutes=5)
    servicio.reenviar_pendientes(sesion)
    assert r.estado == EstadoComprobante.ACEPTADO


def test_no_duplica_si_el_ose_ya_lo_proceso(servicio, sesion, ose, emisor, reloj):
    ose.programar(Comportamiento(tipo="procesar_y_caer"))
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    assert r.estado == EstadoComprobante.PENDIENTE_REENVIO
    reloj.avanzar(minutes=3)
    servicio.reenviar_pendientes(sesion)
    assert r.estado == EstadoComprobante.ACEPTADO
    assert len(ose.recibidos) == 1  # se recuperó el CDR sin reenviar
    assert "cdr_consultado" in [e.tipo for e in r.eventos]


def test_fuera_de_plazo(servicio, sesion, ose, emisor, reloj):
    ose.programar(*[Comportamiento(tipo="caer")] * 50)
    r = servicio.emitir(sesion, hacer_factura(emisor, reloj))
    reloj.avanzar(days=4)
    servicio.reenviar_pendientes(sesion)
    assert r.estado == EstadoComprobante.FUERA_DE_PLAZO
    assert r.proximo_intento_en is None


def test_plazo_en_hora_de_lima():
    # Emitida el 19 dic a las 23:30 en Lima (20 dic 04:30 UTC): vence el 22 dic 23:59:59 Lima.
    emitida = datetime(2026, 12, 20, 4, 30, tzinfo=UTC)
    vence = plazo_envio(emitida, 3)
    assert vence.tzinfo == UTC
    assert (vence.year, vence.month, vence.day, vence.hour) == (2026, 12, 23, 4)


def test_boleta_espera_resumen_por_defecto(servicio, sesion, ose, emisor, reloj):
    r = servicio.emitir(sesion, hacer_boleta(emisor, reloj))
    assert r.estado == EstadoComprobante.PENDIENTE_RESUMEN
    assert ose.recibidos == []


def test_boleta_individual_si_el_ose_lo_acepta(firmante, ose, reloj, sesion, emisor):
    servicio = ServicioFacturacion(firmante, ose, ConfigFacturacion(envio_boletas="individual"), reloj=reloj)
    r = servicio.emitir(sesion, hacer_boleta(emisor, reloj))
    assert r.estado == EstadoComprobante.ACEPTADO
    assert ose.recibidos[0].nombre_zip == "20000000001-03-B001-1.zip"


def test_correlativo_siguiente(servicio, sesion, emisor, reloj):
    servicio.emitir(sesion, hacer_factura(emisor, reloj, correlativo="1"))
    assert servicio.siguiente_correlativo(sesion, emisor.ruc, "01", "F001") == 2
    assert servicio.siguiente_correlativo(sesion, emisor.ruc, "01", "F002") == 1
