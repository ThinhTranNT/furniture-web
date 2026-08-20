#!/bin/sh
set -eu

bootstrap_password="$(cat /run/secrets/postgres_bootstrap_password)"
owner_password="$(cat /run/secrets/postgres_owner_password)"
app_password="$(cat /run/secrets/postgres_app_password)"

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 \
  --set=database_name="$POSTGRES_DB" \
  --set=bootstrap_user="$POSTGRES_USER" \
  --set=bootstrap_password="$bootstrap_password" \
  --set=owner_password="$owner_password" \
  --set=app_password="$app_password" <<'SQL'
ALTER ROLE :"bootstrap_user" PASSWORD :'bootstrap_password';

SELECT format('CREATE ROLE furniture_owner LOGIN PASSWORD %L', :'owner_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'furniture_owner')
\gexec
SELECT format('CREATE ROLE furniture_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'furniture_app')
\gexec

ALTER ROLE furniture_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'owner_password';
ALTER ROLE furniture_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';

ALTER DATABASE :"database_name" OWNER TO furniture_owner;
REVOKE ALL ON DATABASE :"database_name" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"database_name" TO furniture_owner, furniture_app;

REVOKE CREATE ON SCHEMA public FROM PUBLIC, furniture_app;
ALTER SCHEMA public OWNER TO furniture_owner;
GRANT USAGE ON SCHEMA public TO furniture_app;

DO $$
DECLARE object record;
BEGIN
    FOR object IN
        SELECT c.relkind, n.nspname, c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'S')
        ORDER BY CASE WHEN c.relkind IN ('r', 'p') THEN 0 ELSE 1 END
    LOOP
        IF object.relkind = 'S' THEN
            EXECUTE format('ALTER SEQUENCE %I.%I OWNER TO furniture_owner', object.nspname, object.relname);
        ELSE
            EXECUTE format('ALTER TABLE %I.%I OWNER TO furniture_owner', object.nspname, object.relname);
        END IF;
    END LOOP;
END
$$;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO furniture_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO furniture_app;
ALTER DEFAULT PRIVILEGES FOR ROLE furniture_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO furniture_app;
ALTER DEFAULT PRIVILEGES FOR ROLE furniture_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO furniture_app;
SQL
