"""Por dónde sale cada envío. Cambiar de proveedor se hace aquí y en ningún otro sitio.

Un canal nuevo, como WhatsApp, es una función más en `CANALES` y su valor en la
restricción `canal` de la tabla `envios`.
"""

import hashlib
import hmac
import smtplib
import ssl
import time
from dataclasses import dataclass
from email.message import EmailMessage
from uuid import UUID

import httpx

from crm.config import configuracion

ESPERA = 20  # segundos por operación de red


class FalloDefinitivo(Exception):
    """Reintentar daría lo mismo: la dirección no existe o el otro lado lo rechaza."""


@dataclass(frozen=True)
class Salida:
    id: UUID
    canal: str
    destino: str
    responder_a: str | None
    asunto: str
    cuerpo: str


def _correo(s: Salida) -> None:
    cfg = configuracion()
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = cfg.remitente, s.destino, s.asunto
    if s.responder_a:
        m["Reply-To"] = s.responder_a
    # Igual en cada reintento: si llega dos veces, el buzón puede reconocerlo.
    m["Message-ID"] = f"<{s.id}@{cfg.remitente.rpartition('@')[2]}>"
    m.set_content(s.cuerpo)
    if cfg.carpeta_correos:
        cfg.carpeta_correos.mkdir(parents=True, exist_ok=True)
        (cfg.carpeta_correos / f"{s.id}.eml").write_bytes(m.as_bytes())
        return
    tls = ssl.create_default_context()
    desde_el_inicio = cfg.smtp_puerto == 465
    clase = smtplib.SMTP_SSL if desde_el_inicio else smtplib.SMTP
    extra = {"context": tls} if desde_el_inicio else {}
    try:
        with clase(cfg.smtp_servidor, cfg.smtp_puerto, timeout=ESPERA, **extra) as smtp:
            if not desde_el_inicio:
                smtp.starttls(context=tls)
            if cfg.smtp_usuario:
                smtp.login(cfg.smtp_usuario, cfg.smtp_clave.get_secret_value())
            smtp.send_message(m)
    except smtplib.SMTPRecipientsRefused as e:
        if all(codigo >= 500 for codigo, _ in e.recipients.values()):
            raise FalloDefinitivo("El servidor de correo rechazó la dirección") from e
        raise
    except smtplib.SMTPDataError as e:
        if e.smtp_code >= 500:
            raise FalloDefinitivo(f"El servidor de correo rechazó el mensaje ({e.smtp_code})") from e
        raise


def firma(secreto: str, momento: str, cuerpo: bytes) -> str:
    return hmac.new(secreto.encode(), momento.encode() + b"." + cuerpo, hashlib.sha256).hexdigest()


def _webhook(s: Salida) -> None:
    cfg = configuracion()
    if not cfg.webhook_url:
        raise FalloDefinitivo("Ya no hay un sistema externo configurado")
    momento, cuerpo = str(int(time.time())), s.cuerpo.encode()
    r = httpx.post(
        cfg.webhook_url,
        content=cuerpo,
        headers={
            "Content-Type": "application/json",
            "X-Envio": str(s.id),  # quien recibe lo usa para no procesar dos veces
            "X-Momento": momento,
            "X-Firma": firma(cfg.webhook_secreto.get_secret_value(), momento, cuerpo),
        },
        timeout=ESPERA,
        follow_redirects=False,
    )
    if r.is_success:
        return
    if r.status_code in (408, 429) or r.status_code >= 500:
        raise ConnectionError(f"El sistema externo respondió {r.status_code}")
    raise FalloDefinitivo(f"El sistema externo rechazó el aviso ({r.status_code})")


CANALES = {"correo": _correo, "webhook": _webhook}
