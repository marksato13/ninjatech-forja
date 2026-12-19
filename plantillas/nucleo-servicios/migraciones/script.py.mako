"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""

from alembic import op

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Toda tabla nueva: clasificarla en src/nucleo/catalogo_tablas.py.
    # Si es de empresa: organization_id NOT NULL, ENABLE y FORCE ROW LEVEL SECURITY, política e índice.
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
