"""La cola de envíos, sobre PostgreSQL.

Encolar ocurre en la misma transacción que la venta: o quedan los dos o ninguno. Mandar
ocurre después, en `crm.trabajador`, así una API lenta no frena a quien vende.

Garantía: al menos una vez. Si el proceso muere justo después de mandar, se repite.
"""

import logging
from datetime import timedelta
from uuid import UUID, uuid4

from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Organizacion
from sqlalchemy import func, select

from crm.canales import CANALES, FalloDefinitivo, Salida
from crm.comun import Obra
from crm.modelos import Contacto, Envio

_log = logging.getLogger("crm.cola")

# Espera tras cada intento fallido. Al agotarse, queda como fallido y a la vista.
ESPERAS = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=2), timedelta(hours=12))
# Mientras se manda, nadie más lo toma. Pasado esto se da por muerto a quien lo tenía.
RESERVA = timedelta(minutes=5)
POR_VUELTA = 20


def encolar(
    o: Obra,
    canal: str,
    destino: str,
    asunto: str,
    cuerpo: str,
    *,
    contacto: UUID | None = None,
    responder_a: str | None = None,
) -> UUID:
    envio = Envio(
        id=uuid4(),
        organization_id=o.org,
        canal=canal,
        contacto_id=contacto,
        destino=destino,
        responder_a=responder_a,
        asunto=" ".join(asunto.split())[:160],
        cuerpo=cuerpo,
        creado_por=o.actor,
    )
    o.db.add(envio)
    o.db.flush()
    return envio.id


def _tomar(org: UUID) -> tuple[Salida, int] | None:
    """Reserva un envío. `SKIP LOCKED` deja correr varios trabajadores sin repetirse."""
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        e = db.scalar(
            select(Envio)
            .where(Envio.estado.in_(("pendiente", "enviando")), Envio.proximo_en <= func.now())
            .order_by(Envio.proximo_en)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if e is None:
            return None
        e.estado, e.intentos, e.proximo_en = "enviando", e.intentos + 1, func.now() + RESERVA
        return Salida(e.id, e.canal, e.destino, e.responder_a, e.asunto, e.cuerpo), e.intentos


def _no_quiere_correos(org: UUID, envio: UUID) -> bool:
    """Se mira al mandar y no solo al encolar: pudo pedirlo mientras esperaba."""
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        return bool(
            db.scalar(
                select(Contacto.no_escribir).join(Envio, Envio.contacto_id == Contacto.id).where(Envio.id == envio)
            )
        )


def _anotar_resultado(org: UUID, envio: UUID, intento: int, estado: str, error: str | None = None) -> None:
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        e = db.scalar(
            select(Envio)
            .where(Envio.id == envio, Envio.estado == "enviando", Envio.intentos == intento)
            .with_for_update()
        )
        if e is None:  # la reserva venció y otro trabajador lo tiene
            return
        e.ultimo_error = error and error[:300]
        if estado == "pendiente":
            if intento > len(ESPERAS):
                estado = "fallido"
            else:
                e.proximo_en = func.now() + ESPERAS[intento - 1]
        e.estado = estado
        e.terminado_en = None if estado == "pendiente" else func.now()


def mandar_uno(org: UUID) -> bool:
    """Manda el siguiente envío de la empresa. Devuelve si había alguno."""
    tomado = _tomar(org)
    if tomado is None:
        return False
    salida, intento = tomado
    if _no_quiere_correos(org, salida.id):
        _anotar_resultado(org, salida.id, intento, "descartado", "Pidió no recibir correos")
        return True
    try:
        CANALES[salida.canal](salida)
    except FalloDefinitivo as e:
        _log.warning("Envío %s rechazado: %s", salida.id, e)
        _anotar_resultado(org, salida.id, intento, "fallido", str(e))
    except Exception as e:  # noqa: BLE001  # un canal caído no puede detener a los demás
        _log.warning("Envío %s, intento %s: %s", salida.id, intento, type(e).__name__)
        _anotar_resultado(org, salida.id, intento, "pendiente", f"No hubo respuesta ({type(e).__name__})")
    else:
        _anotar_resultado(org, salida.id, intento, "enviado")
    return True


def vuelta() -> int:
    """Una pasada por todas las empresas. Con tope por empresa, para que ninguna acapare."""
    with transaccion() as db:
        empresas = db.scalars(select(Organizacion.id).where(Organizacion.estado == "activa")).all()
    mandados = 0
    for org in empresas:
        for _ in range(POR_VUELTA):
            if not mandar_uno(org):
                break
            mandados += 1
    return mandados
