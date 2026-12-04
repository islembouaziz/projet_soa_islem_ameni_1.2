#!/bin/bash
# SmartHome — PostgreSQL Backup & Recovery Script
# Note: Replication is for High Availability (HA), NOT a substitute for backups!

set -e

CONTAINER_NAME="smarthome-pg-primary"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/../.env"
if [ -f "${ENV_FILE}" ]; then
  set -a
  # shellcheck disable=SC1090
  . "${ENV_FILE}"
  set +a
fi
DB_USER="${POSTGRES_USER:-smarthome}"
DB_NAME="${POSTGRES_DB:-smarthome}"
DB_PASSWORD="${POSTGRES_PASSWORD:-smarthome}"
PRIMARY_DATABASE_URL="${SMARTHOME_DATABASE_URL:-postgresql://${DB_USER}:${DB_PASSWORD}@postgres-primary:5432/${DB_NAME}}"
FAILOVER_DATABASE_URL="${PRIMARY_DATABASE_URL/postgres-primary/postgres-replica}"
BACKUP_DIR="./backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/smarthome_backup_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

case "$1" in
  backup)
    echo "[BACKUP] Creating compressed logical backup..."
    docker exec "${CONTAINER_NAME}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${BACKUP_FILE}"
    echo "[BACKUP] ✓ Saved to ${BACKUP_FILE}"
    ;;
  restore)
    if [ -z "$2" ]; then
      echo "Usage: $0 restore <path-to-backup.sql.gz>"
      exit 1
    fi
    echo "[RESTORE] Restoring database from $2..."
    gunzip -c "$2" | docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${DB_NAME}"
    echo "[RESTORE] ✓ Database restored successfully"
    ;;
  verify-replication)
    echo "[REPLICA] Checking primary replication status..."
    docker exec "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${DB_NAME}" -c "SELECT client_addr, state, sync_state FROM pg_stat_replication;"
    echo "[REPLICA] Checking replica recovery status..."
    docker exec smarthome-pg-replica psql -U "${DB_USER}" -d "${DB_NAME}" -c "SELECT pg_is_in_recovery();"
    ;;
  failover)
    read -r -p "This stops the primary and promotes the replica. Continue? [y/N] " answer
    if [ "$answer" != "y" ] && [ "$answer" != "Y" ]; then
      echo "[FAILOVER] Cancelled."
      exit 1
    fi
    replica_state=$(docker exec smarthome-pg-replica psql -U "${DB_USER}" -d "${DB_NAME}" -Atc "SELECT pg_is_in_recovery();")
    if [ "$replica_state" != "t" ]; then
      echo "[FAILOVER] Replica is not in recovery; refusing to promote it."
      exit 1
    fi
    echo "[FAILOVER] Stopping the old primary..."
    docker stop "${CONTAINER_NAME}"
    echo "[FAILOVER] Promoting the replica..."
    promoted=$(docker exec smarthome-pg-replica psql -U "${DB_USER}" -d "${DB_NAME}" -Atc "SELECT pg_promote(wait_seconds => 30);")
    if [ "$promoted" != "t" ]; then
      echo "[FAILOVER] Promotion did not complete. The old primary is stopped; inspect the PostgreSQL logs."
      exit 1
    fi
    echo "[FAILOVER] Recreating API with the promoted replica as primary..."
    SMARTHOME_DATABASE_URL="${FAILOVER_DATABASE_URL}" \
    SMARTHOME_DATABASE_URL_REPLICA="${FAILOVER_DATABASE_URL}" \
      docker compose -f "${SCRIPT_DIR}/../docker-compose.yml" up -d --no-deps --force-recreate smarthome-api
    echo "[FAILOVER] API is configured to use the promoted replica. The old primary must be rebuilt from this node before normal replication can resume."
    ;;
  *)
    echo "Usage: $0 {backup|restore <file>|verify-replication|failover}"
    exit 1
    ;;
esac
