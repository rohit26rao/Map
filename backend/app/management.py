"""Organization-scoped map management API."""
from __future__ import annotations
import hashlib, os, secrets
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from .db import get_db

router = APIRouter(prefix="/v1/manage", tags=["map management"])
bearer = HTTPBearer(auto_error=False)

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
class OrganizationCreate(StrictModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,62}$")
class SiteCreate(StrictModel):
    name: str = Field(min_length=2, max_length=160)
    address: str | None = Field(default=None, max_length=500)
class BuildingCreate(StrictModel):
    name: str = Field(min_length=1, max_length=120)
    building_code: str | None = Field(default=None, max_length=40)
    sort_order: int = 0
class FloorCreate(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    floor_number: int
    plan_asset_key: str | None = Field(default=None, max_length=500)
class UnitCreate(StrictModel):
    unit_code: str = Field(min_length=1, max_length=40)
    display_label: str = Field(min_length=1, max_length=100)
class NodeCreate(StrictModel):
    building_id: UUID | None = None
    floor_id: UUID | None = None
    unit_id: UUID | None = None
    label: str = Field(min_length=1, max_length=160)
    node_type: Literal["gate","junction","lift","stairs","unit","qr_checkpoint","parking","amenity"]
    x: float | None = Field(default=None, ge=0, le=1)
    y: float | None = Field(default=None, ge=0, le=1)
class EdgeCreate(StrictModel):
    source_node_id: UUID
    target_node_id: UUID
    distance_m: float = Field(gt=0, le=100000)
    accessible: bool = True
    bidirectional: bool = True
    instructions: str | None = Field(default=None, max_length=500)

def execute(session: Session, sql: str, params: dict):
    try:
        return session.execute(text(sql), params)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "Conflicting or invalid related record") from exc
    except SQLAlchemyError as exc:
        session.rollback()
        raise HTTPException(500, "Database operation failed") from exc

def require_org(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                session: Session = Depends(get_db)) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Organization API key required")
    digest = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    row = execute(session, """SELECT organization_id::text AS organization_id
        FROM organization_api_keys WHERE key_hash=:digest AND revoked_at IS NULL""",
        {"digest": digest}).mappings().first()
    if row is None:
        raise HTTPException(401, "Invalid or revoked API key")
    return row["organization_id"]

@router.post("/organizations", status_code=201)
def create_organization(payload: OrganizationCreate,
    x_bootstrap_key: str | None = Header(default=None), session: Session = Depends(get_db)):
    expected = os.getenv("DOORMAP_BOOTSTRAP_KEY", "")
    if not expected or not x_bootstrap_key or not secrets.compare_digest(expected, x_bootstrap_key):
        raise HTTPException(403, "Valid bootstrap key required")
    api_key = secrets.token_urlsafe(40)
    digest = hashlib.sha256(api_key.encode()).hexdigest()
    row = execute(session, """INSERT INTO organizations(name,slug) VALUES(:name,:slug)
        RETURNING id::text AS id,name,slug""", {"name":payload.name,"slug":payload.slug}).mappings().one()
    execute(session, """INSERT INTO organization_api_keys(organization_id,key_hash,label)
        VALUES(CAST(:org AS uuid),:digest,'initial')""", {"org":row["id"],"digest":digest})
    session.commit()
    return {"organization":dict(row),"api_key":api_key,
            "warning":"Copy this key now. Only its SHA-256 hash is stored."}

@router.post("/sites", status_code=201)
def create_site(p: SiteCreate, org: str=Depends(require_org), db: Session=Depends(get_db)):
    row=execute(db, """INSERT INTO sites(organization_id,name,address)
        VALUES(CAST(:org AS uuid),:name,:address)
        RETURNING id::text AS id,organization_id::text AS organization_id,name,address""",
        {"org":org,"name":p.name,"address":p.address}).mappings().one()
    db.commit(); return dict(row)

@router.get("/sites")
def list_sites(org: str=Depends(require_org), db: Session=Depends(get_db)):
    rows=execute(db, """SELECT id::text AS id,name,address,created_at FROM sites
        WHERE organization_id=CAST(:org AS uuid) ORDER BY name""", {"org":org}).mappings().all()
    return [dict(r) for r in rows]

@router.post("/sites/{site_id}/buildings", status_code=201)
def create_building(site_id: UUID,p: BuildingCreate,org: str=Depends(require_org),db: Session=Depends(get_db)):
    row=execute(db, """INSERT INTO buildings(site_id,name,building_code,sort_order)
        SELECT s.id,:name,:code,:sort FROM sites s
        WHERE s.id=CAST(:site AS uuid) AND s.organization_id=CAST(:org AS uuid)
        RETURNING id::text AS id,site_id::text AS site_id,name,building_code,sort_order""",
        {"site":str(site_id),"org":org,"name":p.name,"code":p.building_code,"sort":p.sort_order}).mappings().first()
    if row is None: raise HTTPException(404,"Site not found in this organization")
    db.commit(); return dict(row)

@router.post("/buildings/{building_id}/floors", status_code=201)
def create_floor(building_id: UUID,p: FloorCreate,org: str=Depends(require_org),db: Session=Depends(get_db)):
    row=execute(db, """INSERT INTO floors(building_id,name,floor_number,plan_asset_key)
        SELECT b.id,:name,:num,:asset FROM buildings b JOIN sites s ON s.id=b.site_id
        WHERE b.id=CAST(:building AS uuid) AND s.organization_id=CAST(:org AS uuid)
        RETURNING id::text AS id,building_id::text AS building_id,name,floor_number,plan_asset_key""",
        {"building":str(building_id),"org":org,"name":p.name,"num":p.floor_number,"asset":p.plan_asset_key}).mappings().first()
    if row is None: raise HTTPException(404,"Building not found in this organization")
    db.commit(); return dict(row)

@router.post("/floors/{floor_id}/units", status_code=201)
def create_unit(floor_id: UUID,p: UnitCreate,org: str=Depends(require_org),db: Session=Depends(get_db)):
    row=execute(db, """INSERT INTO units(floor_id,unit_code,display_label)
        SELECT f.id,:code,:label FROM floors f JOIN buildings b ON b.id=f.building_id
        JOIN sites s ON s.id=b.site_id WHERE f.id=CAST(:floor AS uuid)
        AND s.organization_id=CAST(:org AS uuid)
        RETURNING id::text AS id,floor_id::text AS floor_id,unit_code,display_label""",
        {"floor":str(floor_id),"org":org,"code":p.unit_code,"label":p.display_label}).mappings().first()
    if row is None: raise HTTPException(404,"Floor not found in this organization")
    db.commit(); return dict(row)

@router.post("/sites/{site_id}/nodes", status_code=201)
def create_node(site_id: UUID,p: NodeCreate,org: str=Depends(require_org),db: Session=Depends(get_db)):
    params={"site":str(site_id),"org":org,"building":str(p.building_id) if p.building_id else None,
        "floor":str(p.floor_id) if p.floor_id else None,"unit":str(p.unit_id) if p.unit_id else None,
        "label":p.label,"kind":p.node_type,"x":p.x,"y":p.y}
    row=execute(db, """INSERT INTO navigation_nodes(site_id,building_id,floor_id,unit_id,label,node_type,x,y)
        SELECT s.id,b.id,f.id,u.id,:label,:kind,:x,:y FROM sites s
        LEFT JOIN buildings b ON b.id=CAST(:building AS uuid) AND b.site_id=s.id
        LEFT JOIN floors f ON f.id=CAST(:floor AS uuid) AND f.building_id=b.id
        LEFT JOIN units u ON u.id=CAST(:unit AS uuid) AND u.floor_id=f.id
        WHERE s.id=CAST(:site AS uuid) AND s.organization_id=CAST(:org AS uuid)
        AND (:building IS NULL OR b.id IS NOT NULL) AND (:floor IS NULL OR f.id IS NOT NULL)
        AND (:unit IS NULL OR u.id IS NOT NULL)
        RETURNING id::text AS id,site_id::text AS site_id,label,node_type,x,y""",params).mappings().first()
    if row is None: raise HTTPException(404,"Site or related map record not found in this organization")
    db.commit(); return dict(row)

@router.post("/sites/{site_id}/edges", status_code=201)
def create_edge(site_id: UUID,p: EdgeCreate,org: str=Depends(require_org),db: Session=Depends(get_db)):
    row=execute(db, """INSERT INTO navigation_edges(site_id,source_node_id,target_node_id,distance_m,accessible,bidirectional,instructions)
        SELECT s.id,a.id,b.id,:distance,:accessible,:bidirectional,:instructions FROM sites s
        JOIN navigation_nodes a ON a.id=CAST(:source AS uuid) AND a.site_id=s.id
        JOIN navigation_nodes b ON b.id=CAST(:target AS uuid) AND b.site_id=s.id
        WHERE s.id=CAST(:site AS uuid) AND s.organization_id=CAST(:org AS uuid)
        RETURNING id::text AS id,site_id::text AS site_id,source_node_id::text AS source_node_id,
        target_node_id::text AS target_node_id,distance_m,accessible,bidirectional""",
        {"site":str(site_id),"org":org,"source":str(p.source_node_id),"target":str(p.target_node_id),
         "distance":p.distance_m,"accessible":p.accessible,"bidirectional":p.bidirectional,"instructions":p.instructions}).mappings().first()
    if row is None: raise HTTPException(404,"Site or endpoint node not found in this organization")
    db.commit(); return dict(row)

@router.get("/sites/{site_id}/map")
def get_site_map(site_id: UUID,org: str=Depends(require_org),db: Session=Depends(get_db)):
    site=execute(db,"""SELECT id::text AS id,name,address FROM sites
        WHERE id=CAST(:site AS uuid) AND organization_id=CAST(:org AS uuid)""",
        {"site":str(site_id),"org":org}).mappings().first()
    if site is None: raise HTTPException(404,"Site not found in this organization")
    queries={
      "buildings":"""SELECT id::text AS id,name,building_code,sort_order FROM buildings WHERE site_id=CAST(:site AS uuid) ORDER BY sort_order,name""",
      "floors":"""SELECT f.id::text AS id,f.building_id::text AS building_id,f.name,f.floor_number FROM floors f JOIN buildings b ON b.id=f.building_id WHERE b.site_id=CAST(:site AS uuid) ORDER BY b.sort_order,f.floor_number""",
      "units":"""SELECT u.id::text AS id,u.floor_id::text AS floor_id,u.unit_code,u.display_label FROM units u JOIN floors f ON f.id=u.floor_id JOIN buildings b ON b.id=f.building_id WHERE b.site_id=CAST(:site AS uuid) ORDER BY u.unit_code""",
      "nodes":"""SELECT id::text AS id,building_id::text AS building_id,floor_id::text AS floor_id,unit_id::text AS unit_id,label,node_type,x,y FROM navigation_nodes WHERE site_id=CAST(:site AS uuid) ORDER BY label""",
      "edges":"""SELECT id::text AS id,source_node_id::text AS source_node_id,target_node_id::text AS target_node_id,distance_m,accessible,bidirectional,instructions FROM navigation_edges WHERE site_id=CAST(:site AS uuid) ORDER BY id"""
    }
    result={"site":dict(site)}
    for key,sql in queries.items():
        result[key]=[dict(r) for r in execute(db,sql,{"site":str(site_id)}).mappings().all()]
    return result
