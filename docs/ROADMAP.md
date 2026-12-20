# DoorMap roadmap

## Phase 1 — foundation
- [x] API skeleton and demo graph routing
- [x] PostgreSQL/PostGIS schema foundation
- [x] Browser demo with fictional map data
- [ ] Automated tests and CI

## Phase 2 — map authoring
- [ ] Organization/site/building/floor CRUD
- [ ] Floor-plan upload and asset storage
- [ ] 2D map editor for nodes and edges
- [ ] Unit bulk import and validation
- [ ] Map versioning and publish workflow

## Phase 3 — indoor navigation
- [ ] Signed QR checkpoint issue/revoke
- [ ] QR scan and navigation sessions
- [ ] Multi-floor and accessible routing
- [ ] Turn-by-turn instructions and rerouting
- [ ] Offline Android map package

## Phase 4 — DoorEase integration
- [ ] Scoped API credentials
- [ ] RWA/tower/floor/flat ID mappings
- [ ] Destination handoff from parcel records
- [ ] Audit and retry handling

## Phase 5 — production
- [ ] Authentication/RBAC and enforced tenant isolation
- [ ] Security, integration and unit tests
- [ ] CI/CD, monitoring and backup/restore

## Phase 6 — advanced
- [ ] BLE positioning
- [ ] 3D visualization
- [ ] iOS client

## Pilot inputs
A permission-cleared floor plan (PDF/DWG/image), floor/tower naming, entrance/lift/stair positions and non-personal test destinations are required.
