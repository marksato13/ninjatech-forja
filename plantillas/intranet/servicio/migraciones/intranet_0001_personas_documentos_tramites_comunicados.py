"""Intranet: identidades externas, fichas, documentos con versiones, trámites y comunicados.

Revision ID: intranet_0001
Revises: 0003
Create Date: 2026-12-25
"""

import os
import re

from alembic import op

revision = "intranet_0001"
down_revision = "0003"
branch_labels = None
depends_on = None

ROL_APP = os.environ.get("NUCLEO_ROL_APP", "app_request")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", ROL_APP):
    raise SystemExit(f"NUCLEO_ROL_APP inválido: {ROL_APP!r}")

EMPRESA = "organization_id = current_setting('app.current_org')::uuid"
ES_EQUIPO = "current_setting('app.current_alcance', true) = 'equipo'"
TABLAS = (
    "fichas",
    "documentos",
    "versiones_documento",
    "tramites",
    "pasos_tramite",
    "comunicados",
    "lecturas_comunicado",
)


def upgrade() -> None:
    # Global: se consulta antes de saber a qué empresa pertenece quien entra.
    op.execute(
        """
        CREATE TABLE identidades (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            usuario_id  uuid NOT NULL REFERENCES usuarios (id),
            emisor      varchar(255) NOT NULL,
            sujeto      varchar(255) NOT NULL,
            creada_en   timestamptz NOT NULL DEFAULT now(),
            UNIQUE (emisor, sujeto),
            UNIQUE (emisor, usuario_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE fichas (
            organization_id  uuid NOT NULL,
            usuario_id       uuid NOT NULL,
            area             varchar(80),
            cargo            varchar(120),
            telefono         varchar(40),
            jefe_id          uuid,
            PRIMARY KEY (organization_id, usuario_id),
            FOREIGN KEY (organization_id, usuario_id) REFERENCES membresias (organization_id, usuario_id),
            FOREIGN KEY (organization_id, jefe_id) REFERENCES membresias (organization_id, usuario_id),
            CHECK (jefe_id <> usuario_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE documentos (
            id               uuid PRIMARY KEY,
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            titulo           varchar(200) NOT NULL,
            creado_por       uuid NOT NULL REFERENCES usuarios (id),
            creado_en        timestamptz NOT NULL DEFAULT now(),
            retirado_en      timestamptz,
            UNIQUE (organization_id, id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE versiones_documento (
            id               uuid PRIMARY KEY,
            organization_id  uuid NOT NULL,
            documento_id     uuid NOT NULL,
            numero           integer NOT NULL CHECK (numero > 0),
            estado           varchar(20) NOT NULL DEFAULT 'pendiente'
                             CHECK (estado IN ('pendiente', 'vigente', 'reemplazada', 'rechazada')),
            nombre           varchar(200) NOT NULL,
            tipo             varchar(100) NOT NULL,
            tamano           integer NOT NULL CHECK (tamano > 0),
            sha256           varchar(64) NOT NULL,
            subida_por       uuid NOT NULL REFERENCES usuarios (id),
            subida_en        timestamptz NOT NULL DEFAULT now(),
            resuelta_por     uuid REFERENCES usuarios (id),
            resuelta_en      timestamptz,
            motivo           varchar(1000),
            FOREIGN KEY (organization_id, documento_id) REFERENCES documentos (organization_id, id),
            UNIQUE (documento_id, numero),
            CHECK ((estado = 'pendiente') = (resuelta_por IS NULL)),
            -- Nadie aprueba lo que subió.
            CHECK (resuelta_por <> subida_por)
        )
        """
    )
    # La base impide dos versiones vigentes, aunque dos personas aprueben a la vez.
    for estado in ("vigente", "pendiente"):
        op.execute(
            f"CREATE UNIQUE INDEX una_version_{estado} ON versiones_documento (documento_id) WHERE estado = '{estado}'"
        )
    op.execute(
        """
        CREATE TABLE tramites (
            id               uuid PRIMARY KEY,
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            flujo            varchar(40) NOT NULL,
            nombre_flujo     varchar(80) NOT NULL,
            asunto           varchar(160) NOT NULL,
            detalle          text NOT NULL,
            solicitante_id   uuid NOT NULL REFERENCES usuarios (id),
            estado           varchar(20) NOT NULL DEFAULT 'en_curso'
                             CHECK (estado IN ('en_curso', 'aprobado', 'rechazado', 'cancelado')),
            paso_actual      integer NOT NULL DEFAULT 1,
            creado_en        timestamptz NOT NULL DEFAULT now(),
            cerrado_en       timestamptz,
            UNIQUE (organization_id, id),
            CHECK ((estado = 'en_curso') = (cerrado_en IS NULL))
        )
        """
    )
    op.execute("CREATE INDEX tramites_solicitante ON tramites (organization_id, solicitante_id, creado_en DESC)")
    # Los pasos se copian al crear el trámite: cambiar el flujo no altera los que ya están en marcha.
    op.execute(
        """
        CREATE TABLE pasos_tramite (
            organization_id  uuid NOT NULL,
            tramite_id       uuid NOT NULL,
            orden            integer NOT NULL CHECK (orden > 0),
            nombre           varchar(80) NOT NULL,
            tipo             varchar(10) NOT NULL CHECK (tipo IN ('persona', 'area', 'admin')),
            aprobador_id     uuid REFERENCES usuarios (id),
            area             varchar(80),
            dias             integer NOT NULL CHECK (dias > 0),
            vence_el         date,
            decision         varchar(20) CHECK (decision IN ('aprobado', 'rechazado')),
            comentario       varchar(1000),
            decidido_por     uuid REFERENCES usuarios (id),
            decidido_en      timestamptz,
            PRIMARY KEY (tramite_id, orden),
            FOREIGN KEY (organization_id, tramite_id) REFERENCES tramites (organization_id, id),
            CHECK ((tipo = 'persona') = (aprobador_id IS NOT NULL)),
            CHECK ((tipo = 'area') = (area IS NOT NULL)),
            CHECK ((decision IS NULL) = (decidido_por IS NULL))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE comunicados (
            id               uuid PRIMARY KEY,
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            titulo           varchar(160) NOT NULL,
            texto            text NOT NULL,
            -- Vacía: para toda la empresa.
            area             varchar(80),
            pide_confirmar   boolean NOT NULL,
            autor_id         uuid NOT NULL REFERENCES usuarios (id),
            publicado_en     timestamptz NOT NULL DEFAULT now(),
            retirado_en      timestamptz,
            UNIQUE (organization_id, id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE lecturas_comunicado (
            organization_id  uuid NOT NULL,
            comunicado_id    uuid NOT NULL,
            usuario_id       uuid NOT NULL REFERENCES usuarios (id),
            confirmado_en    timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (comunicado_id, usuario_id),
            FOREIGN KEY (organization_id, comunicado_id) REFERENCES comunicados (organization_id, id)
        )
        """
    )
    for tabla in TABLAS:
        op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY aislamiento_empresa ON {tabla} USING ({EMPRESA}) WITH CHECK ({EMPRESA})")
        # Una persona externa (rol cliente) no ve nada de la intranet.
        op.execute(f"CREATE POLICY solo_equipo ON {tabla} AS RESTRICTIVE USING ({ES_EQUIPO}) WITH CHECK ({ES_EQUIPO})")
    op.execute(f"GRANT SELECT, INSERT ON identidades, lecturas_comunicado TO {ROL_APP}")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON fichas, documentos, versiones_documento, tramites, pasos_tramite, comunicados"
        f" TO {ROL_APP}"
    )


def downgrade() -> None:
    for tabla in (*reversed(TABLAS), "identidades"):
        op.execute(f"DROP TABLE IF EXISTS {tabla}")
