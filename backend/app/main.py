"""DoorMap API prototype.

The current data store is intentionally in-memory. Replace it with a tenant-scoped
repository before using this service with real society or resident data.
"""
from __future__ import annotations

import heapq
import os
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(
    title="DoorMap API",
    version="0.3.0",
    description="Indoor/outdoor navigation prototype",
)

# Explicit origins only. Configure DOORMAP_CORS_ORIGINS as a comma-separated
# allowlist in each environment; never use wildcard origins with credentials.
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "DOORMAP_CORS_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Site(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    organization_id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=160)
    address: str | None = Field(default=None, max_length=500)


class Node(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    site_id: str = Field(min_length=1, max_length=80)
    building_id: str = Field(min_length=1, max_length=80)
    floor_id: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=160)
    kind: Literal["gate", "junction", "lift", "stairs", "unit", "qr_checkpoint"]
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)


class Edge(StrictModel):
    source: str = Field(min_length=1, max_length=80)
    target: str = Field(min_length=1, max_length=80)
    distance_m: float = Field(gt=0, le=100_000)
    accessible: bool = True


class RouteRequest(StrictModel):
    site_id: str = Field(min_length=1, max_length=80)
    origin_node_id: str = Field(min_length=1, max_length=80)
    destination_node_id: str = Field(min_length=1, max_length=80)
    accessible_only: bool = False


class RouteResponse(StrictModel):
    site_id: str
    node_ids: list[str]
    distance_m: float
    instructions: list[str]


# Entirely fictional demonstration data. Never put resident PII here.
DEMO_SITE = Site(
    id="site-demo",
    organization_id="org-demo",
    name="Demo Residency",
    address="Fictional demonstration site",
)
NODES: dict[str, Node] = {
    "gate": Node(
        id="gate", site_id="site-demo", building_id="tower-b",
        floor_id="ground", label="Main Gate", kind="gate", x=0.08, y=0.52,
    ),
    "lobby": Node(
        id="lobby", site_id="site-demo", building_id="tower-b",
        floor_id="ground", label="Tower B Lobby", kind="junction", x=0.40, y=0.52,
    ),
    "lift": Node(
        id="lift", site_id="site-demo", building_id="tower-b",
        floor_id="ground", label="Lift 2", kind="lift", x=0.62, y=0.52,
    ),
    "floor12": Node(
        id="floor12", site_id="site-demo", building_id="tower-b",
        floor_id="floor-12", label="Floor 12 Lift Lobby",
        kind="junction", x=0.62, y=0.20,
    ),
    "flat1204": Node(
        id="flat1204", site_id="site-demo", building_id="tower-b",
        floor_id="floor-12", label="Flat 1204", kind="unit", x=0.88, y=0.20,
    ),
}
EDGES = [
    Edge(source="gate", target="lobby", distance_m=24),
    Edge(source="lobby", target="lift", distance_m=12),
    Edge(source="lift", target="floor12", distance_m=34),
    Edge(source="floor12", target="flat1204", distance_m=9),
]


def shortest_path(
    origin: str,
    destination: str,
    accessible_only: bool = False,
) -> tuple[list[str], float]:
    """Return the lowest-distance path using Dijkstra's algorithm."""
    if origin not in NODES or destination not in NODES:
        raise HTTPException(status_code=404, detail="Origin or destination node not found")

    graph: dict[str, list[tuple[str, float]]] = {node_id: [] for node_id in NODES}
    for edge in EDGES:
        if accessible_only and not edge.accessible:
            continue
        graph[edge.source].append((edge.target, edge.distance_m))
        graph[edge.target].append((edge.source, edge.distance_m))

    distances = {origin: 0.0}
    previous: dict[str, str] = {}
    queue = [(0.0, origin)]

    while queue:
        distance, current = heapq.heappop(queue)
        if distance > distances.get(current, float("inf")):
            continue
        if current == destination:
            break
        for neighbour, weight in graph[current]:
            candidate = distance + weight
            if candidate < distances.get(neighbour, float("inf")):
                distances[neighbour] = candidate
                previous[neighbour] = current
                heapq.heappush(queue, (candidate, neighbour))

    if destination not in distances:
        raise HTTPException(status_code=404, detail="No route exists between these points")

    path = [destination]
    while path[-1] != origin:
        path.append(previous[path[-1]])
    return list(reversed(path)), distances[destination]


@app.get("/health")
def health():
    return {"status": "ok", "service": "doormap-api", "version": app.version}


@app.get("/v1/sites/{site_id}", response_model=Site)
def get_site(site_id: str):
    if site_id != DEMO_SITE.id:
        raise HTTPException(status_code=404, detail="Site not found")
    return DEMO_SITE


@app.get("/v1/sites/{site_id}/nodes", response_model=list[Node])
def list_nodes(site_id: str):
    if site_id != DEMO_SITE.id:
        raise HTTPException(status_code=404, detail="Site not found")
    return list(NODES.values())


@app.post("/v1/routes", response_model=RouteResponse)
def create_route(request: RouteRequest):
    if request.site_id != DEMO_SITE.id:
        raise HTTPException(status_code=404, detail="Site not found")

    for node_id in (request.origin_node_id, request.destination_node_id):
        node = NODES.get(node_id)
        if node is None or node.site_id != request.site_id:
            raise HTTPException(status_code=404, detail=f"Node not found: {node_id}")

    path, distance = shortest_path(
        request.origin_node_id,
        request.destination_node_id,
        request.accessible_only,
    )
    instructions = [f"Start at {NODES[path[0]].label}."]
    for node_id in path[1:]:
        node = NODES[node_id]
        if node.kind == "unit":
            instructions.append(f"Destination reached: {node.label}.")
        elif node.kind in ("lift", "stairs"):
            instructions.append(f"Continue to {node.label}.")
        else:
            instructions.append(f"Proceed to {node.label}.")

    return RouteResponse(
        site_id=request.site_id,
        node_ids=path,
        distance_m=round(distance, 1),
        instructions=instructions,
    )


from .management import router as management_router
app.include_router(management_router)
