import pytest
from src.engine.adapter import parse_single_command


def test_walkthrough_execution_leads_to_win(engine, initial_state):
    walkthrough_file = "eval/walkthrough.txt"
    with open(walkthrough_file, "r", encoding="utf-8") as f:
        commands = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

    assert len(commands) == 25, f"Expected exactly 25 commands in walkthrough, found {len(commands)}"

    for step_num, cmd in enumerate(commands, 1):
        action = parse_single_command(cmd)
        result = engine.execute_action(initial_state, action)

        assert result.success is True, f"Walkthrough failed at step {step_num:02d}: '{cmd}'. Reason: {result.reason_code} - {result.narration}"
        assert len(initial_state.inventory) <= 5, f"Step {step_num:02d}: Inventory exceeded 5 items!"
        assert initial_state.coins >= 0, f"Step {step_num:02d}: Coins became negative!"
        assert initial_state.health > 0, f"Step {step_num:02d}: Player died!"

    # Final state assertions
    assert initial_state.world_flags["beacon_restored"] is True
    assert initial_state.world_flags["game_won"] is True
    assert initial_state.world_flags["game_over"] is True
    assert initial_state.coins == 3  # Started with 5, sold 9, spent 11 -> 3
    assert initial_state.health == 10


def test_walkthrough_via_api_endpoints(client):
    new_game = client.post("/api/new", json={}).json()
    sid = new_game["session_id"]

    walkthrough_file = "eval/walkthrough.txt"
    with open(walkthrough_file, "r", encoding="utf-8") as f:
        commands = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

    for step_num, cmd in enumerate(commands, 1):
        turn_res = client.post("/api/turn", json={"session_id": sid, "command": cmd}).json()
        assert turn_res["success"] is True, f"API Turn failed at step {step_num:02d}: '{cmd}'. Detail: {turn_res.get('error')}"

    final_state = turn_res["state"]
    assert final_state["world_flags"]["beacon_restored"] is True
    assert final_state["world_flags"]["game_won"] is True
    assert final_state["world_flags"]["game_over"] is True
    assert turn_res["game_won"] is True
    assert turn_res["game_over"] is True
