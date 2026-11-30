"""Phase 5: SQLite persistence tests.

Covers:
- Creating and retrieving sessions from DB
- Updating persisted state
- Restoring session after restart (new SessionManager, same db_path)
- Unknown session IDs return None
- Turn log created on commit
- Database rollback on failed transactions
- State preservation after narration timeout (HTTP 503)
- Walkthrough with persisted state (win condition in DB)
- Turn log records rejected action with success=False
"""

import copy
import json
import time
import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.exc import OperationalError
from fastapi.testclient import TestClient

from src.db.database import create_db_engine, create_session_factory, init_db
from src.db.models import SessionModel, TurnLogModel
from src.api.session import SessionManager
from src.api.app import create_app
from src.engine.world_loader import load_world
from src.llm.client import LLMTimeoutError, LLMUnavailableError, BaseLLMClient
from src.llm.config import LLMSettings

from typing import List, Dict


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_session_manager(db_path: str) -> SessionManager:
    """Create a fresh SessionManager backed by an isolated SQLite file."""
    engine = create_db_engine(db_path)
    init_db(engine)
    factory = create_session_factory(engine)
    return SessionManager(session_factory=factory)


# ---------------------------------------------------------------------------
# 1. Create and retrieve session
# ---------------------------------------------------------------------------

def test_create_and_retrieve_session(tmp_path):
    """Creating a session persists it; get_session returns a copy from DB."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    sid, state = sm.create_session(world)

    retrieved = sm.get_session(sid)
    assert retrieved is not None
    assert retrieved.current_room == state.current_room
    assert retrieved.inventory == state.inventory
    assert retrieved.coins == state.coins
    assert retrieved.health == state.health


# ---------------------------------------------------------------------------
# 2. Update persisted state
# ---------------------------------------------------------------------------

def test_update_persisted_state(tmp_path):
    """Taking an item via commit_turn updates the DB row."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    sid, state = sm.create_session(world)

    # Manually mutate state to simulate taking brass_key
    new_state = state.model_copy(deep=True)
    new_state.inventory.append("brass_key")
    new_state.room_items["rocky_cove"].remove("brass_key")

    sm.commit_turn(
        session_id=sid,
        new_state=new_state,
        player_input="take the brass key",
        parsed_actions=[{"action": "take", "item_id": "brass_key"}],
        execution_results=[{"action": "take", "success": True}],
        narration="You pick up the brass key.",
        success=True,
        processing_time_ms=10.0,
    )

    retrieved = sm.get_session(sid)
    assert "brass_key" in retrieved.inventory
    assert "brass_key" not in retrieved.room_items["rocky_cove"]


# ---------------------------------------------------------------------------
# 3. Session restored after restart (new SessionManager, same db_path)
# ---------------------------------------------------------------------------

def test_session_restored_after_restart(tmp_path):
    """A new SessionManager instance with the same db_path returns the persisted state."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")

    # First "run" of the app
    sm1 = make_session_manager(db_path)
    sid, state = sm1.create_session(world)

    # Commit a state change
    new_state = state.model_copy(deep=True)
    new_state.inventory.append("brass_key")
    new_state.room_items["rocky_cove"].remove("brass_key")
    sm1.commit_turn(
        session_id=sid,
        new_state=new_state,
        player_input="take brass_key",
        parsed_actions=[],
        execution_results=[],
        narration="Picked up.",
        success=True,
        processing_time_ms=5.0,
    )

    # Simulate restart: new SessionManager on the SAME db file
    sm2 = make_session_manager(db_path)
    restored = sm2.get_session(sid)
    assert restored is not None
    assert "brass_key" in restored.inventory
    assert "brass_key" not in restored.room_items["rocky_cove"]


# ---------------------------------------------------------------------------
# 4. Unknown session ID returns None
# ---------------------------------------------------------------------------

def test_unknown_session_id_returns_none(tmp_path):
    """get_session for a nonexistent session_id returns None."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    result = sm.get_session("nonexistent-session-id-00000")
    assert result is None


def test_unknown_session_id_via_api_returns_404(tmp_path):
    """POST /api/turn with an unknown session_id returns HTTP 404."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    app = create_app(world=world, db_path=db_path)
    api_client = TestClient(app)

    resp = api_client.post(
        "/api/turn",
        json={"session_id": "deadbeef-0000-0000-0000-000000000000", "command": "look"},
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# 5. Turn log created on commit
# ---------------------------------------------------------------------------

def test_turn_log_created_on_commit(tmp_path):
    """After commit_turn(), get_turn_logs() returns exactly one entry with correct fields."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    sid, state = sm.create_session(world)

    sm.commit_turn(
        session_id=sid,
        new_state=state,
        player_input="look",
        parsed_actions=[{"action": "look"}],
        execution_results=[{"action": "look", "success": True}],
        narration="You see the rocky cove.",
        success=True,
        processing_time_ms=7.5,
    )

    logs = sm.get_turn_logs(sid)
    assert len(logs) == 1
    log = logs[0]
    assert log.session_id == sid
    assert log.player_input == "look"
    assert log.success is True
    assert log.narration == "You see the rocky cove."
    assert log.processing_time_ms == pytest.approx(7.5)


def test_multiple_turn_logs_ordered(tmp_path):
    """Multiple commits produce logs in insertion order."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    sid, state = sm.create_session(world)

    for i in range(3):
        sm.commit_turn(
            session_id=sid,
            new_state=state,
            player_input=f"turn {i}",
            parsed_actions=[],
            execution_results=[],
            narration=f"Narration {i}",
            success=True,
            processing_time_ms=float(i),
        )

    logs = sm.get_turn_logs(sid)
    assert len(logs) == 3
    for i, log in enumerate(logs):
        assert log.player_input == f"turn {i}"


# ---------------------------------------------------------------------------
# 6. Database rollback on failed transactions
# ---------------------------------------------------------------------------

def test_database_rollback_on_failed_transaction(tmp_path):
    """If commit_turn raises during DB commit, both state and turn log are rolled back."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    sm = make_session_manager(db_path)

    sid, original_state = sm.create_session(world)

    new_state = original_state.model_copy(deep=True)
    new_state.inventory.append("brass_key")
    new_state.room_items["rocky_cove"].remove("brass_key")

    original_factory = sm.session_factory

    def failing_session_factory():
        db = original_factory()
        original_commit = db.commit

        def raise_on_commit():
            raise OperationalError("INSERT", {}, Exception("Simulated DB commit failure"))

        db.commit = raise_on_commit
        return db

    sm.session_factory = failing_session_factory

    with pytest.raises(OperationalError, match="Simulated DB commit failure"):
        sm.commit_turn(
            session_id=sid,
            new_state=new_state,
            player_input="take brass_key",
            parsed_actions=[{"action": "take", "item_id": "brass_key"}],
            execution_results=[{"action": "take", "success": True}],
            narration="Picked up brass key.",
            success=True,
            processing_time_ms=1.0,
        )

    # Restore factory to inspect DB
    sm.session_factory = original_factory

    # DB state must be unchanged (original_state)
    retrieved = sm.get_session(sid)
    assert retrieved.model_dump() == original_state.model_dump()

    # No turn log should have been written
    logs = sm.get_turn_logs(sid)
    assert len(logs) == 0


# ---------------------------------------------------------------------------
# 7. State preservation after narration timeout (HTTP 503)
# ---------------------------------------------------------------------------

class ParseSucceedsNarrationTimesOut(BaseLLMClient):
    """Test double: parser succeeds once; narrator raises LLMTimeoutError."""

    def __init__(self):
        self.call_count = 0

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens=None,
        response_schema=None,
    ) -> str:
        self.call_count += 1
        if self.call_count == 1:  # parser call
            return json.dumps({
                "status": "actions",
                "actions": [{"action": "take", "item_id": "brass_key"}],
                "clarification_message": None,
            })
        raise LLMTimeoutError("Narration timed out after 15.0s.")


def test_state_preserved_after_narration_timeout_in_db(tmp_path):
    """After HTTP 503 due to narration timeout, the DB row must still hold the original state."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    settings = LLMSettings(mock_llm=False)
    llm_double = ParseSucceedsNarrationTimesOut()
    app = create_app(world=world, settings=settings, llm_client=llm_double, db_path=db_path)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]
    original_snapshot = copy.deepcopy(new_resp["state"])

    turn_resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "command": "take the brass key"},
    )
    assert turn_resp.status_code == 503
    assert "timed out" in turn_resp.json()["detail"].lower()

    # DB state must equal the original pre-turn snapshot
    sm = app.state.session_manager
    db_state = sm.get_session(sid)
    assert db_state.model_dump() == original_snapshot

    # No turn log should have been written (transaction aborted)
    logs = sm.get_turn_logs(sid)
    assert len(logs) == 0


# ---------------------------------------------------------------------------
# 8. Walkthrough persisted state (win condition in DB)
# ---------------------------------------------------------------------------

def test_walkthrough_persisted_state(tmp_path):
    """Replaying eval/walkthrough.txt through the API produces a game_won DB state."""
    from src.engine.adapter import parse_single_command

    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    app = create_app(world=world, db_path=db_path)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    with open("eval/walkthrough.txt", "r", encoding="utf-8") as f:
        commands = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

    last_data = None
    for cmd in commands:
        action = parse_single_command(cmd)
        resp = api_client.post(
            "/api/turn",
            json={"session_id": sid, "actions": [action.model_dump(mode="json")]},
        )
        assert resp.status_code == 200, f"Action '{cmd}' failed: {resp.text}"
        last_data = resp.json()
        assert last_data["success"] is True, f"Action '{cmd}' rejected: {last_data}"

    assert last_data["game_won"] is True, "Walkthrough should produce a win"

    # Verify the win state and all 25 turn logs are persisted in DB
    sm = app.state.session_manager
    final_db_state = sm.get_session(sid)
    assert final_db_state is not None
    assert final_db_state.world_flags.get("game_won") is True
    assert final_db_state.world_flags.get("beacon_restored") is True
    assert len(sm.get_turn_logs(sid)) == len(commands)


# ---------------------------------------------------------------------------
# 9. Turn log records rejected action with success=False
# ---------------------------------------------------------------------------

def test_turn_log_records_rejected_action(tmp_path):
    """An invalid action still produces a turn log entry with success=False."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    app = create_app(world=world, db_path=db_path)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    # This direction doesn't exist from rocky_cove
    resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "actions": [{"action": "move", "direction": "south"}]},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is False

    sm = app.state.session_manager
    logs = sm.get_turn_logs(sid)
    assert len(logs) == 1
    assert logs[0].success is False


# ---------------------------------------------------------------------------
# 10. commit_turn uses a single atomic transaction (state + log together)
# ---------------------------------------------------------------------------

def test_successful_narration_commits_state_and_log(tmp_path):
    """After a successful turn via API, DB has updated state and one turn log."""
    db_path = str(tmp_path / "game.db")
    world = load_world("world/world.yaml")
    app = create_app(world=world, db_path=db_path)
    api_client = TestClient(app)

    new_resp = api_client.post("/api/new", json={}).json()
    sid = new_resp["session_id"]

    resp = api_client.post(
        "/api/turn",
        json={"session_id": sid, "actions": [{"action": "take", "item_id": "brass_key"}]},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    sm = app.state.session_manager
    db_state = sm.get_session(sid)
    assert "brass_key" in db_state.inventory
    assert "brass_key" not in db_state.room_items["rocky_cove"]

    logs = sm.get_turn_logs(sid)
    assert len(logs) == 1
    assert logs[0].success is True
