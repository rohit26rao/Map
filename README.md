# DoorMap
Indoor/outdoor navigation to the exact building, tower, floor and unit.

DoorMap is a multi-tenant navigation platform designed to integrate with DoorEase while remaining independently deployable.

## MVP foundation
- FastAPI routing API with a demo graph
- PostgreSQL/PostGIS schema for organizations, sites, buildings, floors, units and navigation graph
- QR checkpoint positioning model
- Browser demo with fictional data

## Run locally
Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Open `frontend/index.html` in a browser for the demo.

Apply `database/schema.sql` to PostgreSQL with PostGIS enabled.

## Important
This is an early prototype, not production-ready. Standard phone GPS cannot reliably identify a floor or exact flat. Indoor positioning requires QR checkpoints initially; BLE may be added later. Authentication, enforced tenant isolation, signed QR tokens, audit logging, tests, monitoring and production deployment hardening remain outstanding. Use fictional data only.
