"""Rebanada 1: organizaciones, usuarios, membresías, sesiones, clientes y auditoría.

Revision ID: 0001
Revises:
Create Date: 2026-12-19

Clasificación (ver src/nucleo/catalogo_tablas.py):
- De empresa, con RLS activado y forzado: membresias, clientes, auditoria.
- Globales: organizaciones, usuarios, sesiones, bitacora_seguridad.
"""

import os
import re

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Rol con el que entra la aplicación (sin BYPASSRLS, no dueño). Lo crea db/roles.sql.
ROL_APP = os.environ.get("NUCLEO_ROL_APP", "app_request")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", ROL_APP):
    raise SystemExit(f"NUCLEO_ROL_APP inválido: {ROL_APP!r}")

# Empresa activa de la transacción. Sin missing_ok: si no se fijó, error (falla cerrado).
# Si quedó vacía en una conexión reusada, ''::uuid también da error.
EMPRESA_ACTUAL = "current_setting('app.current_org')::uuid"
EMPRESA_O_NULO = "NULLIF(current_setting('app.current_org', true), '')::uuid"
USUARIO_O_NULO = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def _rls_de_empresa(tabla: str) -> None:
    op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")


def upgrade() -> None:
    # ---- Globales -------------------------------------------------------
    op.execute(
        """
        CREATE TABLE organizaciones (
            id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            razon_social  varchar(200) NOT NULL,
            ruc           varchar(11)  NOT NULL UNIQUE CHECK (ruc ~ '^[0-9]{11}$'),
            estado        varchar(20)  NOT NULL DEFAULT 'activa'
                          CHECK (estado IN ('activa', 'suspendida')),
            creada_en     timestamptz  NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE usuarios (
            id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            correo               varchar(320) NOT NULL,
            nombre               varchar(200) NOT NULL,
            clave_hash           text,
            mfa_secreto_cifrado  text,
            mfa_ultimo_paso      integer,
            rol_plataforma       varchar(40) CHECK (rol_plataforma IN ('plataforma_admin')),
            estado               varchar(20) NOT NULL DEFAULT 'pendiente'
                                 CHECK (estado IN ('pendiente', 'activo', 'desactivado')),
            activacion_hash      varchar(64),
            activacion_vence_en  timestamptz,
            creado_en            timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX usuarios_correo_unico ON usuarios (lower(correo))")
    op.execute("CREATE UNIQUE INDEX usuarios_activacion ON usuarios (activacion_hash)")
    op.execute(
        """
        CREATE TABLE sesiones (
            id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            usuario_id   uuid NOT NULL REFERENCES usuarios (id),
            creada_en    timestamptz NOT NULL DEFAULT now(),
            vence_en     timestamptz NOT NULL,
            revocada_en  timestamptz
        )
        """
    )
    op.execute("CREATE INDEX sesiones_usuario ON sesiones (usuario_id)")

    # Bitácora de seguridad (T-13, sección 9). Global: incluye intentos sin empresa.
    op.execute(
        """
        CREATE TABLE bitacora_seguridad (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            evento           varchar(80) NOT NULL,
            resultado        varchar(20) NOT NULL CHECK (resultado IN ('permitido', 'negado', 'fallido', 'exitoso')),
            usuario_id       uuid,
            organization_id  uuid,
            modo_soporte     boolean NOT NULL DEFAULT false,
            detalle          jsonb NOT NULL DEFAULT '{}'::jsonb,
            peticion_id      varchar(64),
            ip               varchar(64),
            ocurrido_en      timestamptz NOT NULL DEFAULT now()
        )
        """
    )

    # ---- De empresa -----------------------------------------------------
    op.execute(
        """
        CREATE TABLE membresias (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            usuario_id       uuid NOT NULL REFERENCES usuarios (id),
            rol              varchar(40) NOT NULL CHECK (rol IN ('admin', 'usuario')),
            estado           varchar(20) NOT NULL DEFAULT 'activa'
                             CHECK (estado IN ('activa', 'desactivada')),
            creada_en        timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, usuario_id),
            UNIQUE (organization_id, id)
        )
        """
    )
    op.execute("CREATE INDEX membresias_usuario ON membresias (usuario_id)")
    _rls_de_empresa("membresias")
    # Lectura: lo de la empresa activa, y las membresías propias en cualquier empresa
    # (la guardia las necesita antes de fijar empresa).
    op.execute(
        f"""CREATE POLICY membresias_leer ON membresias FOR SELECT
            USING (organization_id = {EMPRESA_O_NULO} OR usuario_id = {USUARIO_O_NULO})"""
    )
    op.execute(
        f"""CREATE POLICY membresias_crear ON membresias FOR INSERT
            WITH CHECK (organization_id = {EMPRESA_ACTUAL})"""
    )
    op.execute(
        f"""CREATE POLICY membresias_modificar ON membresias FOR UPDATE
            USING (organization_id = {EMPRESA_ACTUAL})
            WITH CHECK (organization_id = {EMPRESA_ACTUAL})"""
    )

    op.execute(
        """
        CREATE TABLE clientes (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            ruc              varchar(11)  NOT NULL CHECK (ruc ~ '^[0-9]{11}$'),
            razon_social     varchar(200) NOT NULL,
            creado_por       uuid NOT NULL REFERENCES usuarios (id),
            creado_en        timestamptz  NOT NULL DEFAULT now(),
            UNIQUE (organization_id, ruc),
            UNIQUE (organization_id, id)
        )
        """
    )
    _rls_de_empresa("clientes")
    op.execute(
        f"""CREATE POLICY aislamiento_empresa ON clientes
            USING (organization_id = {EMPRESA_ACTUAL})
            WITH CHECK (organization_id = {EMPRESA_ACTUAL})"""
    )

    # Auditoría de negocio: solo se añade. La app tiene SELECT e INSERT, y un
    # disparador impide UPDATE, DELETE y TRUNCATE incluso al dueño.
    op.execute(
        """
        CREATE TABLE auditoria (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL REFERENCES organizaciones (id),
            actor_id         uuid NOT NULL REFERENCES usuarios (id),
            modo_soporte     boolean NOT NULL DEFAULT false,
            accion           varchar(80) NOT NULL,
            entidad          varchar(80) NOT NULL,
            entidad_id       uuid NOT NULL,
            antes            jsonb,
            despues          jsonb,
            peticion_id      varchar(64) NOT NULL,
            ip               varchar(64),
            ocurrido_en      timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("CREATE INDEX auditoria_empresa_fecha ON auditoria (organization_id, ocurrido_en DESC)")
    _rls_de_empresa("auditoria")
    op.execute(
        f"""CREATE POLICY auditoria_leer ON auditoria FOR SELECT
            USING (organization_id = {EMPRESA_ACTUAL})"""
    )
    op.execute(
        f"""CREATE POLICY auditoria_crear ON auditoria FOR INSERT
            WITH CHECK (organization_id = {EMPRESA_ACTUAL})"""
    )
    op.execute(
        """
        CREATE FUNCTION solo_se_anade() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'La tabla % solo admite INSERT', TG_TABLE_NAME;
        END $$
        """
    )
    for tabla in ("auditoria", "bitacora_seguridad"):
        op.execute(
            f"CREATE TRIGGER {tabla}_solo_se_anade BEFORE UPDATE OR DELETE ON {tabla}"
            " FOR EACH ROW EXECUTE FUNCTION solo_se_anade()"
        )
        op.execute(
            f"CREATE TRIGGER {tabla}_sin_truncate BEFORE TRUNCATE ON {tabla}"
            " FOR EACH STATEMENT EXECUTE FUNCTION solo_se_anade()"
        )

    # ---- Permisos del rol de la aplicación ----------------------------
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON organizaciones, usuarios, sesiones TO {ROL_APP}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON membresias, clientes TO {ROL_APP}")
    op.execute(f"GRANT SELECT, INSERT ON auditoria TO {ROL_APP}")
    op.execute(f"GRANT INSERT ON bitacora_seguridad TO {ROL_APP}")


def downgrade() -> None:
    for tabla in (
        "auditoria",
        "clientes",
        "membresias",
        "bitacora_seguridad",
        "sesiones",
        "usuarios",
        "organizaciones",
    ):
        op.execute(f"DROP TABLE IF EXISTS {tabla}")
    op.execute("DROP FUNCTION IF EXISTS solo_se_anade()")
