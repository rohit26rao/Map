-- DoorMap PostgreSQL/PostGIS schema foundation.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE organizations (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), name TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
 status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','archived')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE organization_api_keys (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
 key_hash CHAR(64) NOT NULL UNIQUE, label TEXT NOT NULL DEFAULT 'default',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), revoked_at TIMESTAMPTZ
);
CREATE INDEX organization_api_keys_org_idx ON organization_api_keys(organization_id);
CREATE TABLE sites (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), organization_id UUID NOT NULL REFERENCES organizations(id),
 name TEXT NOT NULL, address TEXT, location GEOGRAPHY(POINT,4326),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(organization_id,name)
);
CREATE INDEX sites_location_gix ON sites USING GIST(location);
CREATE TABLE buildings (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id UUID NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
 name TEXT NOT NULL, building_code TEXT, sort_order INTEGER NOT NULL DEFAULT 0, UNIQUE(site_id,name)
);
CREATE TABLE floors (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), building_id UUID NOT NULL REFERENCES buildings(id) ON DELETE CASCADE,
 name TEXT NOT NULL, floor_number INTEGER NOT NULL, plan_asset_key TEXT, UNIQUE(building_id,floor_number)
);
CREATE TABLE units (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), floor_id UUID NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
 unit_code TEXT NOT NULL, display_label TEXT NOT NULL, UNIQUE(floor_id,unit_code)
);
CREATE TABLE navigation_nodes (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id UUID NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
 building_id UUID REFERENCES buildings(id) ON DELETE CASCADE, floor_id UUID REFERENCES floors(id) ON DELETE CASCADE,
 unit_id UUID REFERENCES units(id) ON DELETE SET NULL, label TEXT NOT NULL,
 node_type TEXT NOT NULL CHECK(node_type IN ('gate','junction','lift','stairs','unit','qr_checkpoint','parking','amenity')),
 x NUMERIC(10,7), y NUMERIC(10,7), location GEOGRAPHY(POINT,4326), created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX navigation_nodes_site_idx ON navigation_nodes(site_id);
CREATE INDEX navigation_nodes_location_gix ON navigation_nodes USING GIST(location);
CREATE TABLE navigation_edges (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id UUID NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
 source_node_id UUID NOT NULL REFERENCES navigation_nodes(id) ON DELETE CASCADE,
 target_node_id UUID NOT NULL REFERENCES navigation_nodes(id) ON DELETE CASCADE,
 distance_m NUMERIC(10,2) NOT NULL CHECK(distance_m > 0), accessible BOOLEAN NOT NULL DEFAULT true,
 bidirectional BOOLEAN NOT NULL DEFAULT true, instructions TEXT, CHECK(source_node_id <> target_node_id)
);
CREATE INDEX navigation_edges_site_idx ON navigation_edges(site_id);
CREATE TABLE qr_checkpoints (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id UUID NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
 node_id UUID NOT NULL REFERENCES navigation_nodes(id) ON DELETE CASCADE, token_hash TEXT NOT NULL UNIQUE,
 active BOOLEAN NOT NULL DEFAULT true, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), revoked_at TIMESTAMPTZ
);
CREATE TABLE integration_mappings (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
 provider TEXT NOT NULL, external_type TEXT NOT NULL, external_id TEXT NOT NULL,
 internal_type TEXT NOT NULL, internal_id UUID NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,provider,external_type,external_id)
);
