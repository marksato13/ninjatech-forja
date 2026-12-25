#!/usr/bin/env bash
# Crea una base de pruebas desde cero por el mismo camino que un despliegue:
# roles (db/roles.sql como administrador) y migraciones (Alembic como app_owner).
# Las pruebas corren después con el rol de la aplicación, como en producción.
#
# Variables: PGHOST, PGPORT, PGUSER, PGPASSWORD (administrador), BD (nombre de la base),
#            CLAVE_OWNER, CLAVE_APP (claves de prueba, nunca las de un entorno real).
set -euo pipefail
NUCLEO="$(cd "$(dirname "$0")/.." && pwd)"
# Una plantilla que extiende el núcleo indica su carpeta, con su propio alembic.ini.
cd "${PROYECTO:-$NUCLEO}"

BD="${BD:-nucleo_pruebas}"
: "${CLAVE_OWNER:?falta CLAVE_OWNER}" "${CLAVE_APP:?falta CLAVE_APP}"

psql -v ON_ERROR_STOP=1 -d postgres -c "DROP DATABASE IF EXISTS ${BD}" -c "CREATE DATABASE ${BD}"
# Los roles son de todo el clúster: en un clúster de pruebas reusado pueden existir ya.
if psql -tA -d postgres -c "SELECT 1 FROM pg_roles WHERE rolname = 'app_request'" | grep -q 1; then
  psql -v ON_ERROR_STOP=1 -d "${BD}" \
    -c "REVOKE CREATE ON SCHEMA public FROM PUBLIC" \
    -c "GRANT USAGE, CREATE ON SCHEMA public TO app_owner" \
    -c "GRANT USAGE ON SCHEMA public TO app_request"
else
  psql -v ON_ERROR_STOP=1 -d "${BD}" -v clave_owner="${CLAVE_OWNER}" -v clave_app="${CLAVE_APP}" -f "${NUCLEO}/db/roles.sql"
fi

HOST="${PGHOST:-localhost}:${PGPORT:-5432}"
NUCLEO_DATABASE_URL_MIGRACIONES="postgresql+psycopg://app_owner:${CLAVE_OWNER}@${HOST}/${BD}" \
  uv run alembic upgrade head
