"""Rebanada 3: personas externas que solo ven lo de su cliente.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-25

Añade el rol `cliente` y el alcance de la transacción (`app.current_alcance`):
- `equipo`: ve todo lo de la empresa activa.
- el id de un cliente: ve solo las filas de ese cliente.
- sin fijar o vacío: no ve ninguna fila. Falla cerrado.
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

ALCANCE = "current_setting('app.current_alcance', true)"
USUARIO_O_NULO = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def upgrade() -> None:
    op.execute("ALTER TABLE membresias DROP CONSTRAINT membresias_rol_check")
    # NOT VALID: la columna nace vacía y no hay filas que revisar. Revisarlas exigiría una
    # empresa activa, porque el RLS forzado también rige para el dueño de las tablas.
    op.execute(
        """
        ALTER TABLE membresias
            ADD COLUMN cliente_id uuid,
            ADD CONSTRAINT membresias_rol_check CHECK (rol IN ('admin', 'usuario', 'cliente')),
            ADD CONSTRAINT membresias_cliente_check CHECK ((rol = 'cliente') = (cliente_id IS NOT NULL)),
            ADD CONSTRAINT membresias_cliente_fk
                FOREIGN KEY (organization_id, cliente_id) REFERENCES clientes (organization_id, id) NOT VALID
        """
    )
    # RESTRICTIVE: se suma a la política de empresa, no la reemplaza.
    op.execute(
        f"""CREATE POLICY alcance_cliente ON clientes AS RESTRICTIVE
            USING ({ALCANCE} = 'equipo' OR id::text = {ALCANCE})
            WITH CHECK ({ALCANCE} = 'equipo')"""
    )
    # La guardia lee la membresía propia antes de conocer el alcance.
    op.execute(
        f"""CREATE POLICY alcance_membresias ON membresias AS RESTRICTIVE
            USING ({ALCANCE} = 'equipo' OR usuario_id = {USUARIO_O_NULO})
            WITH CHECK ({ALCANCE} = 'equipo')"""
    )
    # Un cliente deja rastro de lo que hace, pero no lee el rastro de los demás.
    op.execute(
        f"""CREATE POLICY alcance_auditoria ON auditoria AS RESTRICTIVE FOR SELECT
            USING ({ALCANCE} = 'equipo' OR actor_id = {USUARIO_O_NULO})"""
    )


def downgrade() -> None:
    op.execute("DROP POLICY alcance_auditoria ON auditoria")
    op.execute("DROP POLICY alcance_membresias ON membresias")
    op.execute("DROP POLICY alcance_cliente ON clientes")
    # Falla a propósito si quedan personas con rol `cliente`: quitarlas es decisión de quien revierte.
    op.execute("ALTER TABLE membresias DROP CONSTRAINT membresias_rol_check")
    op.execute("ALTER TABLE membresias ADD CONSTRAINT membresias_rol_check CHECK (rol IN ('admin', 'usuario'))")
    op.execute("ALTER TABLE membresias DROP COLUMN cliente_id")
