"""DoorMap API prototype. In-memory demo only; not production-ready."""
from __future__ import annotations
import heapq
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="DoorMap API", version="0.1.0",
              description="Multi-tenant indoor/outdoor navigation prototype")

class Site(BaseModel):
    id: str
    organization_id: str
    name: str
    address: str | None = None

class Node(BaseModel):
    id: str
    site_id: str
    building_id: str
    floor_id: str
    label: str
    kind: Literal["gate","junction","lift","stairs","unit","qr_checkpoint"]
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)

class Edge(BaseModel):
    source: str
    target: str
    distance_m: float = Field(gt=0)
    accessible: bool = True

class RouteRequest(BaseModel):
    site_id: str
    origin_node_id: str
    destination_node_id: str
    accessible_only: bool = False

class RouteResponse(BaseModel):
    site_id: str
    node_ids: list[str]
    distance_m: float
    instructions: list[str]

# Entirely fictional demo data.
DEMO_SITE = Site(id="site-demo", organization_id="org-demo",
                 name="Demo Residency", address="Fictional demonstration site")
NODES: dict[str, Node] = {
    "gate": Node(id="gate",site_id="site-demo",building_id="tower-b",floor_id="ground",
                 label="Main Gate",kind="gate",x=.08,y=.52),
    "lobby": Node(id="lobby",site_id="site-demo",building_id="tower-b",floor_id="ground",
                  label="Tower B Lobby",kind="junction",x=.40,y=.52),
    "lift": Node(id="lift",site_id="site-demo",building_id="tower-b",floor_id="ground",
                 label="Lift 2",kind="lift",x=.62,y=.52),
    "floor12": Node(id="floor12",site_id="site-demo",building_id="tower-b",floor_id="floor-12",
                    label="Floor 12 Lift Lobby",kind="junction",x=.62,y=.20),
    "flat1204": Node(id="flat1204",site_id="site-demo",building_id="tower-b",floor_id="floor-12",
                     label="Flat 1204",kind="unit",x=.88,y=.20),
}
EDGES = [
    Edge(source="gate",target="lobby",distance_m=24),
    Edge(source="lobby",target="lift",distance_m=12),
    Edge(source="lift",target="floor12",distance_m=34),
    Edge(source="floor12",target="flat1204",distance_m=9),
]

def shortest_path(origin: str, destination: str, accessible_only: bool=False):
    if origin not in NODES or destination not in NODES:
        raise HTTPException(404, "Origin or destination node not found")
    graph = {node_id: [] for node_id in NODES}
    for edge in EDGES:
        if accessible_only and not edge.accessible:
            continue
        graph[edge.source].append((edge.target, edge.distance_m))
        graph[edge.target].append((edge.source, edge.distance_m))
    distances = {origin: 0.0}
    previous = {}
    queue = [(0.0, origin)]
    while queue:
        distance, current = heapq.heappop(queue)
        if distance != distances.get(current):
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
        raise HTTPException(404, "No route exists between these points")
    path = [destination]
    while path[-1] != origin:
        path.append(previous[path[-1]])
    return list(reversed(path)), distances[destination]

@app.get("/health")
def health():
    return {"status":"ok","service":"doormap-api","version":app.version}

@app.get("/v1/sites/{site_id}", response_model=Site)
def get_site(site_id: str):
    if site_id != DEMO_SITE.id:
        raise HTTPException(404, "Site not found")
    return DEMO_SITE

@app.get("/v1/sites/{site_id}/nodes", response_model=list[Node])
def list_nodes(site_id: str):
    if site_id != DEMO_SITE.id:
        raise HTTPException(404, "Site not found")
    return list(NODES.values())

@app.post("/v1/routes", response_model=RouteResponse)
def create_route(request: RouteRequest):
    if request.site_id != DEMO_SITE.id:
        raise HTTPException(404, "Site not found")
    for node_id in (request.origin_node_id, request.destination_node_id):
        if node_id not in NODES or NODES[node_id].site_id != request.site_id:
            raise HTTPException(404, f"Node not found: {node_id}")
    path, distance = shortest_path(request.origin_node_id, request.destination_node_id,
                                   request.accessible_only)
    instructions = [f"Start at {NODES[path[0]].label}."]
    for node_id in path[1:]:
        node = NODES[node_id]
        if node.kind == "unit":
            instructions.append(f"Destination reached: {node.label}.")
        elif node.kind == "lift":
            instructions.append(f"Continue to {node.label}.")
        else:
            instructions.append(f"Proceed to {node.label}.")
    return RouteResponse(site_id=request.site_id,node_ids=path,
                         distance_m=round(distance,1),instructions=instructions)
