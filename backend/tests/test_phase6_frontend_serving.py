"""Phase 6: FastAPI static frontend serving and session recovery tests."""

from fastapi.testclient import TestClient
from src.api.app import create_app
from src.engine.world_loader import load_world


def test_fastapi_serves_production_dist_and_api_routes(tmp_path):
    """FastAPI serves index.html at /, assets at /assets/, and preserves /api/* routes."""
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>The Last Beacon</div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text("console.log('beacon');", encoding="utf-8")

    db_path = str(tmp_path / "test_serving.db")
    world = load_world("world/world.yaml")
    app = create_app(world=world, db_path=db_path, frontend_dist_dir=str(dist_dir))
    client = TestClient(app)

    # Root serves SPA index.html
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "The Last Beacon" in root_resp.text

    # Assets served under /assets/
    asset_resp = client.get("/assets/app.js")
    assert asset_resp.status_code == 200
    assert "beacon" in asset_resp.text

    # Unknown SPA route falls back to index.html
    spa_resp = client.get("/some/client/route")
    assert spa_resp.status_code == 200
    assert "The Last Beacon" in spa_resp.text

    # API routes continue working under /api/
    health_resp = client.get("/api/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "healthy"

    # Unknown /api/* route returns 404 (not index.html)
    missing_api = client.get("/api/nonexistent")
    assert missing_api.status_code == 404


def test_session_recovery_across_backend_restart_via_look_action(tmp_path):
    """Frontend Load flow (POST /api/turn with look) recovers session after backend restart."""
    db_path = str(tmp_path / "restart.db")
    world = load_world("world/world.yaml")

    # App instance 1: create session and take brass_key
    app1 = create_app(world=world, db_path=db_path)
    client1 = TestClient(app1)
    sid = client1.post("/api/new", json={}).json()["session_id"]
    turn1 = client1.post(
        "/api/turn",
        json={"session_id": sid, "actions": [{"action": "take", "item_id": "brass_key"}]},
    )
    assert turn1.status_code == 200
    assert turn1.json()["state"]["inventory"] == ["brass_key"]

    # App instance 2 (simulated restart with same SQLite DB)
    app2 = create_app(world=world, db_path=db_path)
    client2 = TestClient(app2)
    restore_resp = client2.post(
        "/api/turn",
        json={"session_id": sid, "actions": [{"action": "look"}]},
    )
    assert restore_resp.status_code == 200
    data = restore_resp.json()
    assert data["session_id"] == sid
    assert data["success"] is True
    assert data["state"]["inventory"] == ["brass_key"]
    assert data["state"]["current_room"] == "rocky_cove"
