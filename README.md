# DoorMap
Indoor/outdoor navigation to the exact building, tower, floor and unit.

DoorMap is a multi-tenant navigation platform designed to integrate with DoorEase while remaining independently deployable.

## Current prototype
- FastAPI routing API with a fictional in-memory demo graph
- Dijkstra shortest-path routing, including an accessibility filter
- PostgreSQL/PostGIS schema for organizations, sites, buildings, floors, units and navigation graph
- QR checkpoint positioning model
- Browser demo with fictional data
- Request validation, explicit local CORS allowlist and API tests

## Run locally
Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the API documentation.

In a second terminal, serve the browser demo (do not open it directly as a `file://` URL):

```bash
python -m http.server 5500 --directory frontend
```

Then open http://localhost:5500. The API allows localhost:5500 and 127.0.0.1:5500 by default. For another frontend origin, set `DOORMAP_CORS_ORIGINS` to a comma-separated allowlist before starting the API.

## Run tests
From the repository root:

```bash
pytest -q
```

## Database
Apply `database/schema.sql` to PostgreSQL with PostGIS enabled. The current API does **not** use this database yet; its demo records remain in memory and reset when the process restarts.

## Security and production status
This is an early prototype, not production-ready. Do not load real resident or society data. Authentication, enforced tenant isolation, database persistence and migrations, signed/revocable QR tokens, audit logging, upload validation, monitoring and production deployment hardening remain outstanding.

Standard phone GPS cannot reliably identify a floor or exact flat. Indoor positioning requires QR checkpoints initially; BLE may be added later.
