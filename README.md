# DoorMap
Indoor/outdoor navigation to the exact building, tower, floor and unit.

DoorMap is designed to integrate with DoorEase while remaining independently deployable.

## Current prototype
- FastAPI routing API with a fictional in-memory demo graph
- Dijkstra shortest-path routing
- PostgreSQL/PostGIS schema for organizations, sites, buildings, floors, units and navigation graph
- Organization-scoped management API using individually issued bearer API keys
- Map hierarchy, navigation node and edge creation endpoints
- Explicit local CORS allowlist and API tests

## Run the API locally
Requires Python 3.11+ and PostgreSQL 14+ with PostGIS.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Create a PostgreSQL database, enable PostGIS permissions, and apply the schema:

```bash
createdb doormap
psql doormap -c "CREATE EXTENSION IF NOT EXISTS postgis;"
psql doormap -f database/schema.sql
```

Set environment variables before starting the API:

```bash
export DATABASE_URL="postgresql+psycopg://USER:PASSWORD@localhost:5432/doormap"
export DOORMAP_BOOTSTRAP_KEY="replace-with-a-long-random-bootstrap-secret"
export DOORMAP_CORS_ORIGINS="http://localhost:5500,http://127.0.0.1:5500"
uvicorn backend.app.main:app --reload
```

Do not commit secrets or use the example values in production. Use a managed secret store and TLS database connections in deployed environments.

## Organization and map onboarding
1. Create an organization once using `POST /v1/manage/organizations` with header `X-Bootstrap-Key` matching `DOORMAP_BOOTSTRAP_KEY`. The response contains a one-time organization API key.
2. Store that key securely. Send it as `Authorization: Bearer <organization-api-key>` for all other `/v1/manage/*` calls.
3. Create a site with `POST /v1/manage/sites`.
4. Create buildings with `POST /v1/manage/sites/{site_id}/buildings`.
5. Add floors with `POST /v1/manage/buildings/{building_id}/floors`.
6. Add units with `POST /v1/manage/floors/{floor_id}/units`.
7. Add navigation nodes and edges using the site-scoped endpoints.
8. Retrieve the full map hierarchy with `GET /v1/manage/sites/{site_id}/map`.

Interactive API documentation is available at http://127.0.0.1:8000/docs.

## Browser demo
In a second terminal, serve the frontend:

```bash
python -m http.server 5500 --directory frontend
```

Open http://localhost:5500. Configure other allowed origins using `DOORMAP_CORS_ORIGINS`.

## Tests
Run from the repository root:

```bash
pytest -q
```

GitHub Actions runs the test suite on pushes and pull requests to `main`.

## Current limitations and security
This remains an MVP foundation, not a production-ready service. The management API requires PostgreSQL and organization-specific API keys, and stores API keys as SHA-256 hashes. However, key rotation/revocation administration, role-based access control, audit logging, database row-level security, database migrations, map publishing/versioning, upload validation, QR issuance/verification and production monitoring are still outstanding. Keep real resident information out of this prototype.

The demo route still uses fictional in-memory records; it has not yet been migrated to PostgreSQL. Standard smartphone GPS cannot reliably identify a floor or exact flat. Indoor positioning requires QR checkpoints initially; BLE may be added later.
