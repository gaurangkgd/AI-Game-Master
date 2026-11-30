"""Verification tests for Phase 3 pre-Phase-4 behaviours."""

import copy
import json
from typing import List, Dict, Optional
from fastapi.testclient import TestClient

from src.llm.config import LLMSettings
from src.llm.client import BaseLLMClient, LLMTimeoutError, LLMUnavailableError
from src.api.app import create_app


class ParseSucceedsNarrationFailsOrSucceedsClient(BaseLLMClient):
    """Test double: first call (parser) succeeds, second call (narrator) raises or succeeds."""

    def __init__(self, narration_error=None, narration_text="You pick up the Tarnished Brass Key from the wet shingle."):
        self.call_count = 0
        self.narration_error = narration_error
        self.narration_text = narration_text

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema=None,
    ) -> str:
        self.call_count += 1
        if self.call_count == 1:
            return json.dumps({
                "status": "actions",
                "actions": [{"action": "take", "item_id": "brass_key"}],
                "clarification_message": None,
            })
        if self.narration_error is not None:
            raise self.narration_error
        return self.narration_text


def test_narration_timeout_returns_503_and_preserves_state():
    """Behaviour 1: Successful action followed by narration timeout must return HTTP 503
    and preserve the original session state (both in-memory and all references)."""
    client_double = ParseSucceedsNarrationFailsOrSucceedsClient(
        narration_error=LLMTimeoutError("Simulated narration timeout after 15.0s.")
    )
    settings = LLMSettings(mock_llm=False)
    app = create_app(settings=settings, llm_client=client_double)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]
    original_state_snapshot = copy.deepcopy(new_resp["state"])
    state_copy_before = app.state.session_manager.get_session(sid)

    # Trigger turn: parser returns 'take brass_key' (valid), then narrator times out
    turn_resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "command": "take the brass key"},
    )

    assert turn_resp.status_code == 503
    assert "timeout" in turn_resp.json()["detail"].lower()

    # Verify both in-memory session state and prior state reference are completely preserved
    stored_state = app.state.session_manager.get_session(sid).model_dump()
    assert stored_state == original_state_snapshot
    assert state_copy_before.model_dump() == original_state_snapshot


def test_narration_unavailable_returns_503_and_preserves_state():
    """Model unavailability during narration returns HTTP 503 and preserves original state."""
    client_double = ParseSucceedsNarrationFailsOrSucceedsClient(
        narration_error=LLMUnavailableError("Simulated Ollama unavailable.")
    )
    settings = LLMSettings(mock_llm=False)
    app = create_app(settings=settings, llm_client=client_double)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]
    original_state_snapshot = copy.deepcopy(new_resp["state"])

    turn_resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "command": "take the brass key"},
    )

    assert turn_resp.status_code == 503
    assert app.state.session_manager.get_session(sid).model_dump() == original_state_snapshot


def test_successful_narration_commits_copied_state():
    """Successful action + successful narration commits the copied state to session."""
    client_double = ParseSucceedsNarrationFailsOrSucceedsClient(
        narration_text="You stoop down and retrieve the Tarnished Brass Key from the shingle."
    )
    settings = LLMSettings(mock_llm=False)
    app = create_app(settings=settings, llm_client=client_double)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    turn_resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "command": "take the brass key"},
    )
    assert turn_resp.status_code == 200
    data = turn_resp.json()
    assert data["success"] is True
    assert "Tarnished Brass Key" in data["narration"]
    assert data["state"]["inventory"] == ["brass_key"]

    stored = app.state.session_manager.get_session(sid)
    assert stored.inventory == ["brass_key"]
    assert "brass_key" not in stored.room_items["rocky_cove"]


def test_multiple_actions_valid_invalid_valid(client):
    """Behaviour 2: Three actions (valid, invalid, valid) -> first executes,
    second is rejected, third never executes, final state reflects only first."""
    new_resp = client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    payload = {
        "session_id": sid,
        "actions": [
            {"action": "take", "item_id": "brass_key"},   # valid
            {"action": "move", "direction": "south"},     # invalid (no south exit in rocky_cove)
            {"action": "take", "item_id": "sea_amber"},   # valid (must NOT execute)
        ],
    }

    resp = client.post("/api/turn", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["success"] is False
    assert data["reason_code"] == "NO_EXIT_IN_DIRECTION"
    assert len(data["actions_executed"]) == 2
    assert data["actions_executed"][0]["action"] == "take"
    assert data["actions_executed"][0]["success"] is True
    assert data["actions_executed"][1]["action"] == "move"
    assert data["actions_executed"][1]["success"] is False

    # Verify final state
    final_state = data["state"]
    assert final_state["current_room"] == "rocky_cove"
    assert final_state["inventory"] == ["brass_key"]
    assert "brass_key" not in final_state["room_items"]["rocky_cove"]
    assert "sea_amber" in final_state["room_items"]["rocky_cove"]


def test_direct_structured_and_natural_language_compatibility(client):
    """Behaviour 3: Both natural-language command and structured actions follow TurnResponse contract."""
    expected_keys = {
        "session_id",
        "success",
        "actions_executed",
        "error",
        "reason_code",
        "needs_clarification",
        "state",
        "narration",
        "game_over",
        "game_won",
    }

    # Session 1: Natural-language input
    sid_nl = client.post("/api/new", json={}).json()["session_id"]
    resp_nl = client.post("/api/turn", json={"session_id": sid_nl, "command": "take the brass key"})
    assert resp_nl.status_code == 200
    data_nl = resp_nl.json()
    assert set(data_nl.keys()) == expected_keys
    assert data_nl["success"] is True
    assert data_nl["state"]["inventory"] == ["brass_key"]

    # Session 2: Direct structured-action input
    sid_sa = client.post("/api/new", json={}).json()["session_id"]
    resp_sa = client.post(
        "/api/turn",
        json={"session_id": sid_sa, "actions": [{"action": "take", "item_id": "brass_key"}]},
    )
    assert resp_sa.status_code == 200
    data_sa = resp_sa.json()
    assert set(data_sa.keys()) == expected_keys
    assert data_sa["success"] is True
    assert data_sa["state"]["inventory"] == ["brass_key"]

    # Both produce identical game state
    assert data_nl["state"] == data_sa["state"]
