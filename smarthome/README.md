# SmartHome Real Estate Marketplace — Backend

Evolved from the **HouseIQ** SOA Housing Price Prediction project while preserving all existing REST (`api/`, `rest-service/`), SOAP/XML (`soap-service/`), and ML (`*.py`, `api/model.pkl`) components.

---

## Architecture Overview

- **SmartHome API (FastAPI, port `8001`):**
  - PostgreSQL relational database (Users, Properties, PropertyImages, Predictions, Favorites, Enquiries)
  - Primary/Replica read routing (`get_db` for writes, `get_replica_db` for read-heavy catalogue & analytics)
  - JWT authentication (`BUYER`, `SELLER`, `ADMIN`) with `bcrypt` password hashing
  - Idempotent startup demo seeder (25 properties across apartments, villas, houses, studios, penthouses, with curated Unsplash images and ML predictions)
  - ML Price Prediction reusing `api/model.pkl` (Random Forest)
  - AI Price Advisor comparing asking price vs. ML prediction vs. similar properties + SHAP explainability
  - SOAP/XML bridge calling the existing Java JAX-WS service on port `7000`
- **Existing Services (Preserved):**
  - `rest-service/main.py` (port `8000`)
  - `soap-service/` (port `7000`)
  - `api/` (model artifacts & legacy API)

---

## Quick Start (Docker — Recommended with Primary + Replica PostgreSQL)

```bash
cd smarthome
cp .env.example .env
docker compose up --build -d
```

The `.env.example` database and JWT passwords are local demo credentials. Replace them with strong values before deploying beyond a local demo. The API applies Alembic migrations before it starts; uploaded files are stored in the `smarthome_uploads` Docker volume.

The PostgreSQL containers use the official `postgres:16` image and versioned Docker volumes, so an older Bitnami data volume is left untouched.

Services started:
- `postgres-primary` on port `5432` (Read/Write)
- `postgres-replica` on port `5433` (Streaming Read Replica)
- `smarthome-api` on port `8001` (`http://localhost:8001/docs`)

### Verify Replication & Backups

```bash
# Check streaming replication status
bash scripts/backup_restore.sh verify-replication

# Create a logical backup (replication != backup!)
bash scripts/backup_restore.sh backup

# Restore from a backup
bash scripts/backup_restore.sh restore backups/smarthome_backup_YYYYMMDD_HHMMSS.sql.gz

# Interactive demonstration: stop the primary, promote the replica, and point the API to it
bash scripts/backup_restore.sh failover
```

Read requests use the replica when it responds to a health probe and fall back to the primary when the replica is unavailable. The `failover` command is an explicit manual promotion: it confirms the replica is still in recovery, stops the primary, promotes the replica, and recreates the API with the promoted node as its write database. Replication is asynchronous, so commits not yet copied to the replica can be lost. Rebuild the old primary from the promoted node before restoring normal replication; this compose setup does not automate failback.

---

## Local Development (Without Docker)

1. Ensure PostgreSQL is running and create the database `smarthome`.
2. Copy `.env.example` to `.env` and adjust `DATABASE_URL`.
3. Install dependencies:
   ```bash
   cd smarthome
   pip install -r requirements.txt
   ```
4. Run Alembic migrations:
   ```bash
   alembic upgrade head
   ```
5. Start the SmartHome server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
   ```

The server expects the schema to have been migrated with `alembic upgrade head`; it does not create or alter tables at startup.

### Upload a listing image

Authenticate as the listing owner or an admin, then send a `multipart/form-data` request to `POST /api/v1/properties/{property_id}/images/upload` with a `file` field. JPEG, PNG, WebP, and GIF files up to 10 MiB are accepted. The returned `image_url` is served from `/uploads/...`.

---

## API Documentation

See [`API_CONTRACT.md`](./API_CONTRACT.md) for the complete frontend collaboration contract, request/response examples, authentication, and error formats.
