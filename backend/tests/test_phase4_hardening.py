"""Phase 4 Orchestration & API Hardening tests."""

import copy
import json
from typing import List, Dict, Optional
from fastapi.testclient import TestClient

from src.llm.config import LLMSettings
from src.llm.client import BaseLLMClient, LLMTimeoutError, LLMUnavailableError
from src.api.app import create_app


class UnexpectedNarrationCrashClient(BaseLLMClient):
    """Parser succeeds (returns 'take brass_key'), narrator raises unexpected RuntimeError."""

    def __init__(self):
        self.calls = 0

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema=None,
    ) -> str:
        self.calls += 1
        if self.calls == 1:
            return json.dumps({
                "status": "actions",
                "actions": [{"action": "take", "item_id": "brass_key"}],
                "clarification_message": None,
            })
        raise RuntimeError("Unexpected narrator crash!")


class CountingClient(BaseLLMClient):
    """Counts LLM invocations to ensure completed games do not trigger LLM calls."""

    def __init__(self):
        self.calls = 0

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema=None,
    ) -> str:
        self.calls += 1
        return json.dumps({
            "status": "actions",
            "actions": [{"action": "look"}],
            "clarification_message": None,
        })


def test_transaction_rollback_on_unexpected_exception():
    """Unexpected exception after action execution must roll back and preserve original state."""
    crash_client = UnexpectedNarrationCrashClient()
    app = create_app(settings=LLMSettings(mock_llm=False), llm_client=crash_client)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]
    snapshot = copy.deepcopy(new_resp["state"])

    resp = api_client.post("/api/turn", json={"session_id": sid, "command": "take brass key"})
    assert resp.status_code == 500
    assert "Internal orchestration error" in resp.json()["detail"]

    # Original session state must be untouched
    stored = app.state.session_manager.get_session(sid).model_dump()
    assert stored == snapshot
    assert stored["inventory"] == []
    assert "brass_key" in stored["room_items"]["rocky_cove"]


def test_multiple_actions_failure_in_middle_narration_and_commit(client):
    """Valid, invalid, valid -> 1st executes, 2nd fails, 3rd never runs; narration only reflects 1st & 2nd."""
    sid = client.post("/api/new", json={}).json()["session_id"]

    resp = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "command": "take brass_key and move south and take sea_amber",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["success"] is False
    assert data["reason_code"] == "NO_EXIT_IN_DIRECTION"
    assert len(data["actions_executed"]) == 2
    assert data["actions_executed"][0]["success"] is True
    assert data["actions_executed"][1]["success"] is False

    # Narration must reflect 1st (brass_key) and 2nd (cannot go south), never 3rd (Sea Amber)
    assert "Tarnished Brass Key" in data["narration"]
    assert "cannot go south" in data["narration"]
    assert "Sea Amber" not in data["narration"]

    # State committed with only the 1st valid action's change
    assert data["state"]["inventory"] == ["brass_key"]
    assert "sea_amber" in data["state"]["room_items"]["rocky_cove"]


def test_narration_failure_returns_503_and_preserves_state():
    """Timeout or unavailability during narration returns HTTP 503 and preserves session state."""
    class TimeoutNarratorClient(BaseLLMClient):
        def __init__(self, exc):
            self.calls = 0
            self.exc = exc

        def chat_completion(self, messages, temperature=0.0, max_tokens=None, response_schema=None):
            self.calls += 1
            if self.calls == 1:
                return json.dumps({
                    "status": "actions",
                    "actions": [{"action": "take", "item_id": "brass_key"}],
                })
            raise self.exc

    for exc in (LLMTimeoutError("Timed out"), LLMUnavailableError("Unavailable")):
        app = create_app(
            settings=LLMSettings(mock_llm=False),
            llm_client=TimeoutNarratorClient(exc),
        )
        api_client = TestClient(app)
        new_resp = api_client.post("/api/new", json={}).json()
        sid = new_resp["session_id"]
        before = copy.deepcopy(new_resp["state"])

        resp = api_client.post("/api/turn", json={"session_id": sid, "command": "take brass key"})
        assert resp.status_code == 503
        assert app.state.session_manager.get_session(sid).model_dump() == before


def test_api_contracts_and_error_status_codes(client):
    """Verify GET /api/health, POST /api/new, POST /api/turn contracts and HTTP error codes."""
    # Health
    h = client.get("/api/health")
    assert h.status_code == 200
    assert set(h.json().keys()) == {"ok", "status", "title", "version"}

    # New game
    n = client.post("/api/new", json={})
    assert n.status_code == 200
    assert set(n.json().keys()) == {"session_id", "state", "narration", "game_over", "game_won"}
    sid = n.json()["session_id"]

    # Malformed JSON body -> 422
    bad_json = client.post("/api/turn", content="{not valid json", headers={"Content-Type": "application/json"})
    assert bad_json.status_code == 422

    # Invalid field type -> 422
    bad_type = client.post("/api/turn", json={"session_id": sid, "actions": "not-a-list"})
    assert bad_type.status_code == 422

    # Missing session_id -> 400
    no_sid = client.post("/api/turn", json={"command": "look"})
    assert no_sid.status_code == 400

    # Unknown session_id -> 404
    unknown_sid = client.post("/api/turn", json={"session_id": "missing-id", "command": "look"})
    assert unknown_sid.status_code == 404

    # Empty command -> 200 with success=False, MISSING_ARGUMENT
    empty_cmd = client.post("/api/turn", json={"session_id": sid, "command": "   "})
    assert empty_cmd.status_code == 200
    assert empty_cmd.json()["success"] is False
    assert empty_cmd.json()["reason_code"] == "MISSING_ARGUMENT"


def test_completed_game_rejects_nl_and_structured_actions():
    """Once game_over is True (won or lost), both NL and structured turns are rejected with GAME_ALREADY_OVER."""
    counting_client = CountingClient()
    app = create_app(settings=LLMSettings(mock_llm=False), llm_client=counting_client)
    api_client = TestClient(app)

    sid = api_client.post("/api/new", json={}).json()["session_id"]

    # Mark session as won/completed
    done_state = app.state.session_manager.get_session(sid)
    done_state.world_flags["beacon_restored"] = True
    done_state.world_flags["game_won"] = True
    done_state.world_flags["game_over"] = True
    app.state.session_manager.set_session(sid, done_state)
    snapshot = copy.deepcopy(done_state.model_dump())

    # 1. Natural-language turn after game over (must NOT call LLM)
    nl_resp = api_client.post("/api/turn", json={"session_id": sid, "command": "look around"})
    assert nl_resp.status_code == 200
    nl_data = nl_resp.json()
    assert nl_data["success"] is False
    assert nl_data["reason_code"] == "GAME_ALREADY_OVER"
    assert nl_data["game_over"] is True
    assert nl_data["game_won"] is True
    assert counting_client.calls == 0
    assert app.state.session_manager.get_session(sid).model_dump() == snapshot

    # 2. Direct structured-action turn after game over
    sa_resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "actions": [{"action": "move", "direction": "north"}]},
    )
    assert sa_resp.status_code == 200
    sa_data = sa_resp.json()
    assert sa_data["success"] is False
    assert sa_data["reason_code"] == "GAME_ALREADY_OVER"
    assert app.state.session_manager.get_session(sid).model_dump() == snapshot


def test_direct_action_compatibility_preserved(client):
    """Existing direct structured-action format continues to work across multi-step turns."""
    sid = client.post("/api/new", json={}).json()["session_id"]

    resp = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "actions": [
                {"action": "take", "item_id": "brass_key"},
                {"action": "move", "direction": "north"},
            ],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert len(data["actions_executed"]) == 2
    assert data["state"]["current_room"] == "bluff_path"
    assert data["state"]["inventory"] == ["brass_key"]
