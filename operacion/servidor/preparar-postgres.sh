#!/bin/sh
set -eu

: "${PG_RUNTIME_PASSWORD:?Falta la contraseña del rol de aplicación}"
psql -X --no-password --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    --set ON_ERROR_STOP=1 --single-transaction --file - <<'SQL'
\getenv runtime_password PG_RUNTIME_PASSWORD
SELECT 'CREATE ROLE incendios_runtime LOGIN'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'incendios_runtime')
\gexec
ALTER ROLE incendios_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
    PASSWORD :'runtime_password';
REVOKE ALL ON DATABASE incendios FROM PUBLIC;
GRANT CONNECT ON DATABASE incendios TO incendios_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SQL
