"""Rebanada 2: sesión completa.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-21

- tokens_refresco (global): refresco con rotación; reusar uno ya usado revoca la sesión.
- sesiones: última actividad (inactividad) y reautenticación reciente.
- usuarios: freno de intentos y cambio de factor MFA pendiente de confirmar.
"""

import os
import re

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

ROL_APP = os.environ.get("NUCLEO_ROL_APP", "app_request")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", ROL_APP):
    raise SystemExit(f"NUCLEO_ROL_APP inválido: {ROL_APP!r}")


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE sesiones
            ADD COLUMN ultima_actividad timestamptz NOT NULL DEFAULT now(),
            ADD COLUMN reautenticada_en timestamptz
        """
    )
    op.execute(
        """
        ALTER TABLE usuarios
            ADD COLUMN mfa_secreto_pendiente text,
            ADD COLUMN intentos_fallidos integer NOT NULL DEFAULT 0,
            ADD COLUMN bloqueado_hasta timestamptz
        """
    )
    op.execute(
        """
        CREATE TABLE tokens_refresco (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            sesion_id   uuid NOT NULL REFERENCES sesiones (id),
            token_hash  varchar(64) NOT NULL UNIQUE,
            creado_en   timestamptz NOT NULL DEFAULT now(),
            usado_en    timestamptz
        )
        """
    )
    op.execute("CREATE INDEX tokens_refresco_sesion ON tokens_refresco (sesion_id)")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON tokens_refresco TO {ROL_APP}")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS tokens_refresco")
    op.execute(
        "ALTER TABLE usuarios DROP COLUMN mfa_secreto_pendiente,"
        " DROP COLUMN intentos_fallidos, DROP COLUMN bloqueado_hasta"
    )
    op.execute("ALTER TABLE sesiones DROP COLUMN ultima_actividad, DROP COLUMN reautenticada_en")
