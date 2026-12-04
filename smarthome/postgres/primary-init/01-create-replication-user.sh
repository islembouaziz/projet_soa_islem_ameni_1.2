#!/usr/bin/env bash
set -e

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set ON_ERROR_STOP=1 \
  --set replication_password="$POSTGRES_REPLICATION_PASSWORD" <<'SQL'
CREATE ROLE repl_user WITH LOGIN REPLICATION PASSWORD :'replication_password';
SELECT pg_create_physical_replication_slot('smarthome_replica');
SQL
