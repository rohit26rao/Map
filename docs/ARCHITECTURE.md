# DoorMap architecture

DoorMap is an independently deployable multi-tenant navigation service. DoorEase is an integration client, not the owner of core map/routing data.

## Clients
- Android Kotlin: first mobile client; QR scan and turn-by-turn navigation.
- Web: admin map editor and browser navigation; MapLibre GL JS for 2D.
- Three.js: optional 3D building/floor visualization.
- iOS Swift: later client using the same API.

## Backend and data
FastAPI exposes versioned APIs. PostgreSQL/PostGIS stores organizations, sites, buildings, floors, units and spatial metadata. Navigation nodes and weighted edges form a graph. Dijkstra is used initially; A* can replace it for larger graphs.

## Positioning
Outdoor GPS is an approximate approach signal. QR checkpoints anchor indoor position for MVP. BLE can be introduced later for continuous positioning. Standard smartphone GPS cannot reliably determine floor or exact apartment.

## Integration and privacy
DoorEase should use scoped service credentials and explicit external-ID mappings for RWA, tower, floor and flat IDs. Public routing APIs must not expose resident phone numbers or other personal data.

## Production gates
Implement authentication, RBAC, tenant authorization, PostgreSQL RLS, signed/revocable QR tokens, audit events, rate limits, tests, TLS, secrets management, backups and monitoring before real deployments.
