"""Flujo de emisión: calcular, generar, firmar, guardar, enviar, leer CDR, reenviar.

Reglas aplicadas (fuentes en la investigación T-22 y T-23):
- El XML firmado se guarda ANTES de enviarlo: un comprobante firmado nunca se pierde.
- Sin respuesta del OSE o excepción 0100-0999: se reintenta dentro del plazo. Antes de
  cada reenvío se consulta el CDR (getStatusCdr, manual SEE p. 21-22) para no enviar
  dos veces un comprobante que el OSE ya procesó.
- Pasado el plazo de envío (3 días, RS 117-2017 art. 15.1) el comprobante queda
  FUERA_DE_PLAZO: ya no vale como electrónico y lo resuelve una persona.
- Rechazado (2000-3999) o error de formato (1000-1999): no se reintenta; se corrige
  y se emite un comprobante nuevo.
- Con OSE no se puede pasar a SUNAT directo ni a SEE-SOL (RS 117-2017 art. 12.2);
  la contingencia es autorizar un segundo OSE en Clave SOL (art. 11.1): aquí basta
  con cambiar el adaptador.
"""

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .almacen import EventoComprobante, RegistroComprobante
from .calculo import calcular
from .catalogos import LEYENDA_MONTO_EN_LETRAS, TipoComprobante
from .cdr import CDRInvalido, EstadoComprobante, clasificar_codigo, leer_cdr
from .config import ConfigFacturacion
from .dominio import Comprobante
from .empaquetado import empaquetar, nombre_base
from .firma import Firmante
from .letras import monto_en_letras
from .ose import AdaptadorOSE, ErrorConexionOSE, RespuestaOSE
from .ubl import generar_xml

LIMA = ZoneInfo("America/Lima")
ESTADOS_FINALES = {
    EstadoComprobante.ACEPTADO,
    EstadoComprobante.ACEPTADO_CON_OBSERVACIONES,
    EstadoComprobante.RECHAZADO,
    EstadoComprobante.ERROR_FORMATO,
    EstadoComprobante.FUERA_DE_PLAZO,
}


def plazo_envio(emitido_en: datetime, dias: int) -> datetime:
    """Fin del día (hora de Lima) N días calendario después de la fecha de emisión.

    El cómputo exacto del plazo está por confirmar con un contador.
    """
    fecha = emitido_en.astimezone(LIMA).date() + timedelta(days=dias)
    return datetime.combine(fecha, time.max, tzinfo=LIMA).astimezone(UTC)


class ServicioFacturacion:
    def __init__(
        self,
        firmante: Firmante,
        ose: AdaptadorOSE,
        config: ConfigFacturacion | None = None,
        reloj: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self.firmante = firmante
        self.ose = ose
        self.config = config or ConfigFacturacion()
        self.reloj = reloj

    # --- numeración -----------------------------------------------------------
    @staticmethod
    def siguiente_correlativo(sesion: Session, ruc: str, tipo: str, serie: str) -> int:
        """Siguiente número de la serie. En PostgreSQL esto irá con bloqueo de fila
        sobre una tabla de series; la restricción única evita duplicados igual."""
        actual = sesion.scalar(
            select(func.max(RegistroComprobante.correlativo)).where(
                RegistroComprobante.ruc_emisor == ruc,
                RegistroComprobante.tipo == tipo,
                RegistroComprobante.serie == serie,
            )
        )
        return (actual or 0) + 1

    # --- emisión --------------------------------------------------------------
    def emitir(self, sesion: Session, comprobante: Comprobante) -> RegistroComprobante:
        ahora = self.reloj()
        totales = calcular(comprobante, self.config.tasa_igv)
        if LEYENDA_MONTO_EN_LETRAS not in comprobante.leyendas:
            letras = monto_en_letras(totales.importe_total, comprobante.moneda)
            comprobante = replace(comprobante, leyendas={LEYENDA_MONTO_EN_LETRAS: letras, **comprobante.leyendas})
        xml_firmado = self.firmante.firmar(generar_xml(comprobante, totales))
        registro = RegistroComprobante(
            organization_id=comprobante.organization_id,
            ruc_emisor=comprobante.emisor.ruc,
            tipo=comprobante.tipo.value,
            serie=comprobante.serie,
            correlativo=int(comprobante.correlativo),
            nombre_archivo=nombre_base(comprobante),
            moneda=comprobante.moneda,
            importe_total=totales.importe_total,
            estado=EstadoComprobante.PENDIENTE_ENVIO.value,
            xml_firmado=xml_firmado,
            emitido_en=comprobante.emitido_en,
            plazo_envio_hasta=plazo_envio(comprobante.emitido_en, self.config.plazo_envio_dias),
            intentos=0,
            creado_en=ahora,
            actualizado_en=ahora,
        )
        sesion.add(registro)
        self._evento(sesion, registro, "firmado", f"Importe {totales.importe_total} {registro.moneda}")
        sesion.commit()  # guardado antes de enviar

        if comprobante.tipo == TipoComprobante.BOLETA and self.config.envio_boletas == "resumen":
            self._cambiar(
                sesion,
                registro,
                EstadoComprobante.PENDIENTE_RESUMEN,
                "Boleta a la espera del resumen diario (rebanada 2)",
            )
            sesion.commit()
            return registro

        self._enviar(sesion, registro)
        return registro

    # --- reenvío --------------------------------------------------------------
    def reenviar_pendientes(self, sesion: Session) -> list[RegistroComprobante]:
        """Para un planificador (Celery beat cuando exista el núcleo)."""
        ahora = self.reloj()
        pendientes = sesion.scalars(
            select(RegistroComprobante).where(
                RegistroComprobante.estado == EstadoComprobante.PENDIENTE_REENVIO.value,
                RegistroComprobante.proximo_intento_en <= ahora,
            )
        ).all()
        for registro in pendientes:
            if ahora > registro.plazo_envio_hasta:
                self._fuera_de_plazo(sesion, registro)
                continue
            consulta = self._consultar(registro)
            if consulta is not None and consulta.cdr_zip is not None:
                self._evento(sesion, registro, "cdr_consultado", "El OSE ya tenía el comprobante; no se reenvía")
                self._aplicar_respuesta(sesion, registro, consulta)
                sesion.commit()
                continue
            self._enviar(sesion, registro)
        return list(pendientes)

    # --- internos -------------------------------------------------------------
    def _consultar(self, registro: RegistroComprobante) -> RespuestaOSE | None:
        try:
            return self.ose.consultar_cdr(registro.ruc_emisor, registro.tipo, registro.serie, registro.correlativo)
        except ErrorConexionOSE:
            return None

    def _enviar(self, sesion: Session, registro: RegistroComprobante) -> None:
        ahora = self.reloj()
        if ahora > registro.plazo_envio_hasta:
            self._fuera_de_plazo(sesion, registro)
            return
        registro.intentos += 1
        nombre_zip = f"{registro.nombre_archivo}.zip"
        try:
            respuesta = self.ose.enviar_comprobante(
                nombre_zip, empaquetar(registro.nombre_archivo, registro.xml_firmado)
            )
        except ErrorConexionOSE as exc:
            self._programar_reenvio(sesion, registro, f"Sin respuesta del OSE: {exc}")
            sesion.commit()
            return
        self._aplicar_respuesta(sesion, registro, respuesta)
        sesion.commit()

    def _aplicar_respuesta(self, sesion, registro, respuesta: RespuestaOSE) -> None:
        if respuesta.excepcion is not None:
            exc = respuesta.excepcion
            registro.codigo_respuesta = exc.codigo
            registro.descripcion_respuesta = exc.mensaje
            try:
                estado = clasificar_codigo(exc.codigo)
            except CDRInvalido:
                estado = EstadoComprobante.PENDIENTE_REENVIO
            if estado == EstadoComprobante.PENDIENTE_REENVIO:
                self._programar_reenvio(sesion, registro, f"Excepción {exc.codigo}: {exc.mensaje}")
            else:
                self._cambiar(sesion, registro, estado, f"Excepción {exc.codigo}: {exc.mensaje}")
            return
        try:
            lectura = leer_cdr(respuesta.cdr_zip, registro.nombre_archivo)
        except (CDRInvalido, Exception) as exc:  # noqa: BLE001
            self._programar_reenvio(sesion, registro, f"CDR ilegible: {exc}")
            return
        if lectura.documento and lectura.documento != registro.numero:
            self._programar_reenvio(
                sesion,
                registro,
                f"El CDR responde a {lectura.documento}, no a {registro.numero}",
            )
            return
        registro.cdr_xml = lectura.xml
        registro.cdr_firma_valida = lectura.firma_valida
        registro.codigo_respuesta = lectura.codigo
        registro.descripcion_respuesta = lectura.descripcion
        registro.observaciones = (
            json.dumps(
                [{"codigo": o.codigo, "descripcion": o.descripcion} for o in lectura.observaciones],
                ensure_ascii=False,
            )
            if lectura.observaciones
            else None
        )
        registro.proximo_intento_en = None
        self._cambiar(sesion, registro, lectura.estado, f"CDR {lectura.codigo}: {lectura.descripcion}")

    def _programar_reenvio(self, sesion, registro, motivo: str) -> None:
        ahora = self.reloj()
        espera = min(
            self.config.reintento_base_minutos * 2 ** max(registro.intentos - 1, 0),
            self.config.reintento_max_minutos,
        )
        registro.proximo_intento_en = ahora + timedelta(minutes=espera)
        self._cambiar(sesion, registro, EstadoComprobante.PENDIENTE_REENVIO, motivo)

    def _fuera_de_plazo(self, sesion, registro) -> None:
        registro.proximo_intento_en = None
        self._cambiar(
            sesion,
            registro,
            EstadoComprobante.FUERA_DE_PLAZO,
            "Venció el plazo de envío sin CDR (RS 117-2017 art. 15.1). Requiere revisión.",
        )
        sesion.commit()

    def _cambiar(self, sesion, registro, estado: EstadoComprobante, detalle: str) -> None:
        registro.estado = estado.value
        registro.actualizado_en = self.reloj()
        self._evento(sesion, registro, estado.value, detalle)

    def _evento(self, sesion, registro, tipo: str, detalle: str) -> None:
        sesion.add(
            EventoComprobante(
                comprobante=registro,
                organization_id=registro.organization_id,
                en=self.reloj(),
                tipo=tipo,
                detalle=detalle[:2000],
            )
        )
