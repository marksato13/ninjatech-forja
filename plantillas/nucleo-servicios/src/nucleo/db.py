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


@lru_cache
def motor() -> Engine:
    url = configuracion().database_url.get_secret_value()
    return create_engine(url, pool_pre_ping=True)


@lru_cache
def _fabrica() -> sessionmaker[Session]:
    return sessionmaker(bind=motor(), expire_on_commit=False)


def fijar_contexto(sesion: Session, *, organizacion: UUID | None, usuario: UUID | None) -> None:
    """Fija empresa y usuario para la transacción en curso, y solo para ella."""
    sesion.execute(
        text("SELECT set_config('app.current_org', :org, true), set_config('app.current_user_id', :usr, true)"),
        {"org": str(organizacion) if organizacion else "", "usr": str(usuario) if usuario else ""},
    )


@contextmanager
def transaccion(*, organizacion: UUID | None = None, usuario: UUID | None = None) -> Iterator[Session]:
    """Una transacción con su contexto. Commit al salir bien, rollback si hay error."""
    sesion = _fabrica()()
    try:
        with sesion.begin():
            fijar_contexto(sesion, organizacion=organizacion, usuario=usuario)
            yield sesion
    finally:
        sesion.close()
