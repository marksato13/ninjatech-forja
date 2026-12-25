"""Proceso que manda lo que espera en la cola.

    uv run python -m crm.trabajador

Corre aparte de la API. Se pueden tener varios a la vez.
"""

import logging
import signal
import threading

from sqlalchemy.exc import SQLAlchemyError

from crm.cola import vuelta
from crm.config import configuracion

PAUSA = 2  # segundos sin nada que mandar


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("crm.trabajador")
    configuracion()
    parar = threading.Event()
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, lambda *_: parar.set())
    log.info("Trabajador en marcha")
    while not parar.is_set():
        try:
            mandados = vuelta()
        except SQLAlchemyError:
            log.exception("La base no respondió")
            parar.wait(15)
            continue
        if mandados:
            log.info("Mandados: %s", mandados)
        else:
            parar.wait(PAUSA)
    log.info("Trabajador detenido")


if __name__ == "__main__":
    main()
