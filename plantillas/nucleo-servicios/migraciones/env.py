"""Entorno de Alembic. Usa el rol dueño de las tablas, separado del de la app."""

import os

from alembic import context
from sqlalchemy import create_engine

url = os.environ.get("NUCLEO_DATABASE_URL_MIGRACIONES")
if not url:
    raise SystemExit("Falta NUCLEO_DATABASE_URL_MIGRACIONES (rol dueño, no el de la aplicación).")


def correr() -> None:
    motor = create_engine(url)
    with motor.connect() as conexion:
        context.configure(connection=conexion, transaction_per_migration=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    context.configure(url=url, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    correr()
