"""Portal de cliente: solicitudes, mensajes, documentos y cobros.

Revision ID: portal_0001
Revises: 0003
Create Date: 2026-12-25

Cada tabla lleva dos barreras en la base: la empresa activa y el alcance de la
persona (ver la migración 0003 del núcleo).
"""

import os
import re

from alembic import op

revision = "portal_0001"
down_revision = "0003"
branch_labels = None
depends_on = None

ROL_APP = os.environ.get("NUCLEO_ROL_APP", "app_request")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", ROL_APP):
    raise SystemExit(f"NUCLEO_ROL_APP inválido: {ROL_APP!r}")

EMPRESA = "organization_id = current_setting('app.current_org')::uuid"
ALCANCE = "current_setting('app.current_alcance')"
ES_EQUIPO = f"{ALCANCE} = 'equipo'"


def _aislar(tabla: str, *, por_cliente: bool = True, solo_escribe_el_equipo: bool = False) -> None:
    op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY aislamiento_empresa ON {tabla} USING ({EMPRESA}) WITH CHECK ({EMPRESA})")
    if por_cliente:
        propio = f"({ES_EQUIPO} OR cliente_id::text = {ALCANCE})"
        op.execute(f"CREATE POLICY alcance ON {tabla} AS RESTRICTIVE USING {propio} WITH CHECK {propio}")
    if solo_escribe_el_equipo:
        op.execute(f"CREATE POLICY crea_equipo ON {tabla} AS RESTRICTIVE FOR INSERT WITH CHECK ({ES_EQUIPO})")
        op.execute(f"CREATE POLICY cambia_equipo ON {tabla} AS RESTRICTIVE FOR UPDATE USING ({ES_EQUIPO})")


def upgrade() -> None:
    # Numeración por empresa. Una persona cliente no ve las solicitudes ajenas, así que
    # calcular max(numero) + 1 le daría números repetidos.
    op.execute(
        """
        CREATE TABLE contadores_solicitud (
            organization_id  uuid PRIMARY KEY REFERENCES organizaciones (id),
            ultimo           integer NOT NULL
        )
        """
    )
    _aislar("contadores_solicitud", por_cliente=False)

    op.execute(
        """
        CREATE TABLE solicitudes (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            cliente_id       uuid NOT NULL,
            numero           integer NOT NULL,
            asunto           varchar(160) NOT NULL,
            estado           varchar(20) NOT NULL DEFAULT 'recibida'
                             CHECK (estado IN ('recibida', 'en_curso', 'esperando_cliente', 'resuelta')),
            creada_por       uuid NOT NULL REFERENCES usuarios (id),
            creada_en        timestamptz NOT NULL DEFAULT now(),
            actualizada_en   timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, cliente_id) REFERENCES clientes (organization_id, id),
            UNIQUE (organization_id, numero),
            UNIQUE (organization_id, cliente_id, id)
        )
        """
    )
    op.execute("CREATE INDEX solicitudes_recientes ON solicitudes (organization_id, actualizada_en DESC)")
    _aislar("solicitudes")

    op.execute(
        """
        CREATE TABLE mensajes_solicitud (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            cliente_id       uuid NOT NULL,
            solicitud_id     uuid NOT NULL,
            autor_id         uuid NOT NULL REFERENCES usuarios (id),
            del_equipo       boolean NOT NULL,
            texto            varchar(4000) NOT NULL,
            creado_en        timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, cliente_id, solicitud_id)
                REFERENCES solicitudes (organization_id, cliente_id, id)
        )
        """
    )
    op.execute("CREATE INDEX mensajes_de_solicitud ON mensajes_solicitud (solicitud_id, creado_en)")
    _aislar("mensajes_solicitud")
    # Nadie de fuera puede firmar como el equipo.
    op.execute(
        f"CREATE POLICY firma ON mensajes_solicitud AS RESTRICTIVE FOR INSERT WITH CHECK (del_equipo = ({ES_EQUIPO}))"
    )

    op.execute(
        """
        CREATE TABLE documentos (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            cliente_id       uuid NOT NULL,
            nombre           varchar(200) NOT NULL,
            tipo             varchar(100) NOT NULL,
            tamano           integer NOT NULL CHECK (tamano > 0),
            sha256           char(64) NOT NULL,
            subido_por       uuid NOT NULL REFERENCES usuarios (id),
            creado_en        timestamptz NOT NULL DEFAULT now(),
            retirado_en      timestamptz,
            FOREIGN KEY (organization_id, cliente_id) REFERENCES clientes (organization_id, id)
        )
        """
    )
    op.execute("CREATE INDEX documentos_de_cliente ON documentos (organization_id, cliente_id, creado_en DESC)")
    _aislar("documentos", solo_escribe_el_equipo=True)

    op.execute(
        """
        CREATE TABLE cobros (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            cliente_id       uuid NOT NULL,
            concepto         varchar(200) NOT NULL,
            moneda           char(3) NOT NULL CHECK (moneda IN ('PEN', 'USD')),
            importe          numeric(12, 2) NOT NULL CHECK (importe > 0),
            vence_el         date NOT NULL,
            estado           varchar(20) NOT NULL DEFAULT 'pendiente'
                             CHECK (estado IN ('pendiente', 'pagado', 'anulado')),
            pagado_el        date,
            referencia       varchar(100),
            creado_por       uuid NOT NULL REFERENCES usuarios (id),
            creado_en        timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, cliente_id) REFERENCES clientes (organization_id, id),
            CHECK ((estado = 'pagado') = (pagado_el IS NOT NULL))
        )
        """
    )
    op.execute("CREATE INDEX cobros_de_cliente ON cobros (organization_id, cliente_id, vence_el)")
    _aislar("cobros", solo_escribe_el_equipo=True)

    op.execute(f"GRANT SELECT, INSERT, UPDATE ON contadores_solicitud, solicitudes, documentos, cobros TO {ROL_APP}")
    op.execute(f"GRANT SELECT, INSERT ON mensajes_solicitud TO {ROL_APP}")


def downgrade() -> None:
    for tabla in ("cobros", "documentos", "mensajes_solicitud", "solicitudes", "contadores_solicitud"):
        op.execute(f"DROP TABLE IF EXISTS {tabla}")
