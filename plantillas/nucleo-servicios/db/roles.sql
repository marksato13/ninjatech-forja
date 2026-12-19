-- Roles de base de datos del núcleo (T-12). Se corre UNA vez por entorno, como
-- administrador de la base, ANTES de las migraciones. Las claves llegan como
-- variables de psql; nunca se escriben en el repositorio:
--
--   psql "$URL_ADMIN" -v ON_ERROR_STOP=1 \
--        -v clave_owner="$CLAVE_OWNER" -v clave_app="$CLAVE_APP" \
--        -f db/roles.sql
--
-- app_owner   Dueño de las tablas. Solo corre migraciones desde el pipeline.
--             Sin BYPASSRLS por ahora: esta rebanada no tiene migraciones de
--             datos. T-12 propone darle BYPASSRLS cuando las haya (decisión abierta).
-- app_request Peticiones web. Sin SUPERUSER, sin BYPASSRLS, no es dueño de nada.

CREATE ROLE app_owner LOGIN PASSWORD :'clave_owner'
    NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
CREATE ROLE app_request LOGIN PASSWORD :'clave_app'
    NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOINHERIT;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO app_owner;
GRANT USAGE ON SCHEMA public TO app_request;
