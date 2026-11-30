import pytest
from src.models.actions import Action


def test_valid_movement(engine, initial_state):
    # From rocky_cove, move north to bluff_path
    res = engine.execute_action(initial_state, Action(action="move", direction="north"))
    assert res.success is True
    assert initial_state.current_room == "bluff_path"
    assert "Winding Bluff Path" in res.narration

    # From bluff_path, move west to cottage_porch
    res2 = engine.execute_action(initial_state, Action(action="move", direction="west"))
    assert res2.success is True
    assert initial_state.current_room == "cottage_porch"


def test_invalid_direction(engine, initial_state):
    # From rocky_cove, south is off the cliff/sea
    res = engine.execute_action(initial_state, Action(action="move", direction="south"))
    assert res.success is False
    assert res.reason_code == "NO_EXIT_IN_DIRECTION"
    assert initial_state.current_room == "rocky_cove"


def test_missing_direction(engine, initial_state):
    res = engine.execute_action(initial_state, Action(action="move"))
    assert res.success is False
    assert res.reason_code == "MISSING_ARGUMENT"


def test_move_after_game_over(engine, initial_state):
    initial_state.world_flags["game_over"] = True
    res = engine.execute_action(initial_state, Action(action="move", direction="north"))
    assert res.success is False
    assert res.reason_code == "GAME_ALREADY_OVER"
