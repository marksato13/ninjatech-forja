"""Conexión a PostgreSQL y contexto de empresa por transacción (T-12).

El contexto se fija con `set_config(..., true)`: dura solo la transacción en
curso. Así funciona con PgBouncer en modo transacción y una conexión reusada
nunca hereda la empresa de la petición anterior.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from nucleo.config import configuracion

# Alcance del personal de la empresa: ve a todos sus clientes.
EQUIPO = "equipo"


@lru_cache
def motor() -> Engine:
    url = configuracion().database_url.get_secret_value()
    return create_engine(url, pool_pre_ping=True)


@lru_cache
def _fabrica() -> sessionmaker[Session]:
    return sessionmaker(bind=motor(), expire_on_commit=False)


def fijar_contexto(
    sesion: Session, *, organizacion: UUID | None, usuario: UUID | None, alcance: str | UUID | None = None
) -> None:
    """Fija empresa, usuario y alcance para la transacción en curso, y solo para ella.

    `alcance` es EQUIPO o el id del cliente al que pertenece la persona. Sin alcance,
    la base no entrega datos de clientes.
    """
    sesion.execute(
        text(
            "SELECT set_config('app.current_org', :org, true), set_config('app.current_user_id', :usr, true),"
            " set_config('app.current_alcance', :alc, true)"
        ),
        {
            "org": str(organizacion) if organizacion else "",
            "usr": str(usuario) if usuario else "",
            "alc": str(alcance) if alcance else "",
        },
    )


@contextmanager
def transaccion(
    *, organizacion: UUID | None = None, usuario: UUID | None = None, alcance: str | UUID | None = None
) -> Iterator[Session]:
    """Una transacción con su contexto. Commit al salir bien, rollback si hay error."""
    sesion = _fabrica()()
    try:
        with sesion.begin():
            fijar_contexto(sesion, organizacion=organizacion, usuario=usuario, alcance=alcance)
            yield sesion
    finally:
        sesion.close()
