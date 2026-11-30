import pytest


def test_api_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["title"] == "The Last Beacon"
    assert data["version"] == "1.0.0"


def test_api_new_game_endpoint(client):
    response = client.post("/api/new", json={})
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert data["state"]["current_room"] == "rocky_cove"
    assert data["state"]["health"] == 10
    assert data["state"]["coins"] == 5
    assert data["state"]["inventory"] == []
    assert data["game_over"] is False
    assert data["game_won"] is False
    assert "Welcome to The Last Beacon" in data["narration"]


def test_api_turn_with_command_string(client):
    new_resp = client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    # Turn 1: take brass_key
    turn1 = client.post("/api/turn", json={"session_id": sid, "command": "take brass_key"}).json()
    assert turn1["success"] is True
    assert "brass_key" in turn1["state"]["inventory"]

    # Turn 2: move north
    turn2 = client.post("/api/turn", json={"session_id": sid, "command": "move north"}).json()
    assert turn2["success"] is True
    assert turn2["state"]["current_room"] == "bluff_path"


def test_api_turn_stops_at_first_invalid_action(client):
    new_resp = client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    # Sequence with an invalid middle action:
    # 1. take brass_key (valid)
    # 2. move south (invalid - off cliff)
    # 3. take sea_amber (should NOT be reached!)
    cmd_sequence = "take brass_key; move south; take sea_amber"
    turn = client.post("/api/turn", json={"session_id": sid, "command": cmd_sequence}).json()

    assert turn["success"] is False
    assert turn["reason_code"] == "NO_EXIT_IN_DIRECTION"
    assert len(turn["actions_executed"]) == 2  # Stopped at second action
    assert turn["actions_executed"][0]["success"] is True
    assert turn["actions_executed"][1]["success"] is False
    assert "brass_key" in turn["state"]["inventory"]
    assert "sea_amber" not in turn["state"]["inventory"]  # 3rd action never ran!


def test_api_turn_invalid_session(client):
    resp = client.post("/api/turn", json={"session_id": "non_existent_uuid", "command": "look"})
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


def test_api_turn_missing_session_id(client):
    resp = client.post("/api/turn", json={"command": "look"})
    assert resp.status_code == 400
    assert "error" in resp.json()


def test_api_brief_section8_compatibility_fields(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["ok"] is True

    new_resp = client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    # Accepts 'input' alias in addition to 'command'
    turn_resp = client.post("/api/turn", json={"session_id": sid, "input": "take the brass key"})
    assert turn_resp.status_code == 200
    data = turn_resp.json()
    assert data["success"] is True
    assert data["needs_clarification"] is False
    assert "brass_key" in data["state"]["inventory"]

    # Clarification sets needs_clarification=True
    clar_resp = client.post("/api/turn", json={"session_id": sid, "input": "what should i do"})
    assert clar_resp.status_code == 200
    assert clar_resp.json()["needs_clarification"] is True

    # Unknown session includes 'error' alongside 'detail'
    missing = client.post("/api/turn", json={"session_id": "missing-id", "input": "look"})
    assert missing.status_code == 404
    assert "error" in missing.json() and "detail" in missing.json()
