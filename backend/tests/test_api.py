from fastapi.testclient import TestClient

from backend.app import main

client = TestClient(main.app)


def test_health_reports_service_and_version():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "doormap-api",
        "version": "0.3.0",
    }


def test_site_and_nodes_are_available_for_demo_site():
    assert client.get("/v1/sites/site-demo").status_code == 200
    nodes = client.get("/v1/sites/site-demo/nodes")
    assert nodes.status_code == 200
    assert {node["id"] for node in nodes.json()} == set(main.NODES)


def test_unknown_site_returns_404():
    response = client.get("/v1/sites/not-a-real-site")
    assert response.status_code == 404


def test_route_returns_expected_gate_to_flat_path_and_distance():
    response = client.post(
        "/v1/routes",
        json={
            "site_id": "site-demo",
            "origin_node_id": "gate",
            "destination_node_id": "flat1204",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["node_ids"] == ["gate", "lobby", "lift", "floor12", "flat1204"]
    assert payload["distance_m"] == 79.0
    assert payload["instructions"][0] == "Start at Main Gate."
    assert payload["instructions"][-1] == "Destination reached: Flat 1204."


def test_route_works_in_reverse():
    response = client.post(
        "/v1/routes",
        json={
            "site_id": "site-demo",
            "origin_node_id": "flat1204",
            "destination_node_id": "gate",
        },
    )
    assert response.status_code == 200
    assert response.json()["node_ids"] == [
        "flat1204", "floor12", "lift", "lobby", "gate"
    ]


def test_unknown_node_returns_404():
    response = client.post(
        "/v1/routes",
        json={
            "site_id": "site-demo",
            "origin_node_id": "gate",
            "destination_node_id": "missing-node",
        },
    )
    assert response.status_code == 404


def test_invalid_route_payload_returns_422():
    response = client.post(
        "/v1/routes",
        json={
            "site_id": "site-demo",
            "origin_node_id": "gate",
            "destination_node_id": "flat1204",
            "unexpected_field": "must be rejected",
        },
    )
    assert response.status_code == 422


def test_cors_allows_configured_local_frontend_origin():
    response = client.options(
        "/v1/routes",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"


def test_management_routes_are_registered():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/v1/manage/organizations" in paths
    assert "/v1/manage/sites" in paths
    assert "/v1/manage/sites/{site_id}/map" in paths
    assert "/v1/manage/sites/{site_id}/nodes" in paths
    assert "/v1/manage/sites/{site_id}/edges" in paths


def test_management_endpoints_require_database_configuration():
    # CI runs without DATABASE_URL; management must fail closed rather than
    # silently writing to an in-memory store.
    import os
    if not os.getenv("DATABASE_URL"):
        response = client.get("/v1/manage/sites")
        assert response.status_code == 503
