#!/usr/bin/env bash
set -euo pipefail

primary_host="postgres-primary"
replication_user="${POSTGRES_REPLICATION_USER:-repl_user}"
replication_password="${POSTGRES_REPLICATION_PASSWORD:?POSTGRES_REPLICATION_PASSWORD is required}"
replica_slot="smarthome_replica"

if [ ! -s "${PGDATA}/PG_VERSION" ]; then
  echo "[REPLICA] Waiting for primary and replication user..."
  until PGPASSWORD="$replication_password" psql \
    --host="$primary_host" --username="$replication_user" --dbname=postgres \
    --command="SELECT 1" >/dev/null 2>&1; do
    sleep 2
  done

  echo "[REPLICA] Copying primary cluster with pg_basebackup..."
  export PGPASSWORD="$replication_password"
  pg_basebackup \
    --host="$primary_host" \
    --username="$replication_user" \
    --pgdata="$PGDATA" \
    --wal-method=stream \
    --write-recovery-conf \
    --slot="$replica_slot" \
    --progress
  unset PGPASSWORD
  printf 'postgres-primary:5432:replication:%s:%s\n' "$replication_user" "$replication_password" > "${PGDATA}/.pgpass"
  chmod 600 "${PGDATA}/.pgpass"
fi

exec /usr/local/bin/docker-entrypoint.sh postgres \
  -c hot_standby=on \
  -c max_wal_senders=10 \
  -c max_replication_slots=10 \
  -c hba_file=/etc/postgresql/pg_hba.conf
