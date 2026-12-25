"""CRM: contactos, oportunidades, tareas, historia y cola de envíos.

Revision ID: crm_0001
Revises: 0003
Create Date: 2026-12-25

Cada tabla lleva dos barreras en la base: la empresa activa y que quien mira sea del
equipo. Una persona con rol `cliente` no recibe ninguna fila.
"""

import os
import re

from alembic import op

revision = "crm_0001"
down_revision = "0003"
branch_labels = None
depends_on = None

ROL_APP = os.environ.get("NUCLEO_ROL_APP", "app_request")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", ROL_APP):
    raise SystemExit(f"NUCLEO_ROL_APP inválido: {ROL_APP!r}")

EMPRESA = "organization_id = current_setting('app.current_org')::uuid"
ES_EQUIPO = "current_setting('app.current_alcance') = 'equipo'"
TABLAS = ("fuentes", "contactos", "oportunidades", "tareas", "envios", "actividades")


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE fuentes (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            nombre           varchar(80) NOT NULL,
            token_hash       char(64) NOT NULL UNIQUE,
            creada_por       uuid NOT NULL REFERENCES usuarios (id),
            creada_en        timestamptz NOT NULL DEFAULT now(),
            ultimo_uso       timestamptz,
            cerrada_en       timestamptz
        )
        """
    )
    op.execute(
        """
        CREATE TABLE contactos (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            nombre           varchar(200) NOT NULL,
            empresa          varchar(200),
            correo           varchar(320) CHECK (correo = lower(correo)),
            telefono         varchar(40),
            origen           varchar(80) NOT NULL,
            no_escribir      boolean NOT NULL DEFAULT false,
            creado_por       uuid REFERENCES usuarios (id),
            creado_en        timestamptz NOT NULL DEFAULT now(),
            CHECK (correo IS NOT NULL OR telefono IS NOT NULL),
            UNIQUE (organization_id, id)
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX contactos_un_correo ON contactos (organization_id, correo)")
    op.execute(
        """
        CREATE TABLE oportunidades (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            contacto_id      uuid NOT NULL,
            titulo           varchar(160) NOT NULL,
            etapa            varchar(40) NOT NULL,
            etapa_desde      timestamptz NOT NULL DEFAULT now(),
            estado           varchar(20) NOT NULL DEFAULT 'abierta'
                             CHECK (estado IN ('abierta', 'ganada', 'perdida')),
            responsable_id   uuid REFERENCES usuarios (id),
            moneda           char(3) NOT NULL DEFAULT 'PEN' CHECK (moneda IN ('PEN', 'USD')),
            importe          numeric(12, 2) CHECK (importe > 0),
            cierre_previsto  date,
            motivo_perdida   varchar(200),
            creada_por       uuid REFERENCES usuarios (id),
            creada_en        timestamptz NOT NULL DEFAULT now(),
            cerrada_en       timestamptz,
            CHECK ((estado = 'abierta') = (cerrada_en IS NULL)),
            CHECK ((estado = 'perdida') = (motivo_perdida IS NOT NULL)),
            FOREIGN KEY (organization_id, contacto_id) REFERENCES contactos (organization_id, id),
            UNIQUE (organization_id, contacto_id, id)
        )
        """
    )
    op.execute("CREATE INDEX oportunidades_tablero ON oportunidades (organization_id, estado, etapa, etapa_desde)")
    op.execute(
        """
        CREATE TABLE tareas (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            contacto_id      uuid NOT NULL,
            oportunidad_id   uuid,
            titulo           varchar(160) NOT NULL,
            vence_el         date NOT NULL,
            responsable_id   uuid REFERENCES usuarios (id),
            creada_en        timestamptz NOT NULL DEFAULT now(),
            del_embudo       boolean NOT NULL DEFAULT false,
            hecha_en         timestamptz,
            anulada_en       timestamptz,
            CHECK (hecha_en IS NULL OR anulada_en IS NULL),
            FOREIGN KEY (organization_id, contacto_id) REFERENCES contactos (organization_id, id),
            FOREIGN KEY (organization_id, contacto_id, oportunidad_id)
                REFERENCES oportunidades (organization_id, contacto_id, id)
        )
        """
    )
    op.execute(
        "CREATE INDEX tareas_pendientes ON tareas (organization_id, responsable_id, vence_el)"
        " WHERE hecha_en IS NULL AND anulada_en IS NULL"
    )
    op.execute(
        """
        CREATE TABLE envios (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            canal            varchar(20) NOT NULL CHECK (canal IN ('correo', 'webhook')),
            contacto_id      uuid,
            destino          varchar(320) NOT NULL,
            responder_a      varchar(320),
            asunto           varchar(160) NOT NULL,
            cuerpo           varchar(10000) NOT NULL,
            estado           varchar(20) NOT NULL DEFAULT 'pendiente'
                             CHECK (estado IN ('pendiente', 'enviando', 'enviado', 'fallido', 'descartado')),
            intentos         integer NOT NULL DEFAULT 0,
            proximo_en       timestamptz NOT NULL DEFAULT now(),
            ultimo_error     varchar(300),
            creado_por       uuid REFERENCES usuarios (id),
            creado_en        timestamptz NOT NULL DEFAULT now(),
            terminado_en     timestamptz,
            FOREIGN KEY (organization_id, contacto_id) REFERENCES contactos (organization_id, id),
            UNIQUE (organization_id, id)
        )
        """
    )
    op.execute(
        "CREATE INDEX envios_por_mandar ON envios (organization_id, proximo_en)"
        " WHERE estado IN ('pendiente', 'enviando')"
    )
    op.execute(
        """
        CREATE TABLE actividades (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            contacto_id      uuid NOT NULL,
            oportunidad_id   uuid,
            envio_id         uuid,
            tipo             varchar(20) NOT NULL
                             CHECK (tipo IN ('llamada', 'reunion', 'nota', 'correo', 'interesado', 'cambio')),
            texto            varchar(10000) NOT NULL,
            autor_id         uuid REFERENCES usuarios (id),
            ocurrida_en      timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, contacto_id) REFERENCES contactos (organization_id, id),
            FOREIGN KEY (organization_id, contacto_id, oportunidad_id)
                REFERENCES oportunidades (organization_id, contacto_id, id),
            FOREIGN KEY (organization_id, envio_id) REFERENCES envios (organization_id, id)
        )
        """
    )
    op.execute("CREATE INDEX actividades_de_contacto ON actividades (organization_id, contacto_id, ocurrida_en DESC)")

    for tabla in TABLAS:
        op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY aislamiento_empresa ON {tabla} USING ({EMPRESA}) WITH CHECK ({EMPRESA})")
        op.execute(f"CREATE POLICY solo_equipo ON {tabla} AS RESTRICTIVE USING ({ES_EQUIPO}) WITH CHECK ({ES_EQUIPO})")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON fuentes, contactos, oportunidades, tareas, envios TO {ROL_APP}")
    # Sin UPDATE: la historia no se reescribe.
    op.execute(f"GRANT SELECT, INSERT ON actividades TO {ROL_APP}")


def downgrade() -> None:
    for tabla in reversed(TABLAS):
        op.execute(f"DROP TABLE IF EXISTS {tabla}")
