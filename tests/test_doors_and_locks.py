import pytest
from src.models.actions import Action


def test_locked_cottage_door_blocks_movement(engine, initial_state):
    # Move to cottage_porch
    engine.execute_action(initial_state, Action(action="move", direction="north"))
    engine.execute_action(initial_state, Action(action="move", direction="west"))
    assert initial_state.current_room == "cottage_porch"

    # Try to move west through locked cottage_door
    res = engine.execute_action(initial_state, Action(action="move", direction="west"))
    assert res.success is False
    assert res.reason_code == "DOOR_LOCKED"
    assert initial_state.current_room == "cottage_porch"


def test_unlocking_door_without_key_or_wrong_location(engine, initial_state):
    # Move to cottage_porch without brass_key
    engine.execute_action(initial_state, Action(action="move", direction="north"))
    engine.execute_action(initial_state, Action(action="move", direction="west"))

    # Try to use brass_key when not in inventory
    res = engine.execute_action(initial_state, Action(action="use", item_id="brass_key"))
    assert res.success is False
    assert res.reason_code == "ITEM_NOT_IN_INVENTORY"

    # Now pick up brass_key in rocky_cove
    initial_state.current_room = "rocky_cove"
    engine.execute_action(initial_state, Action(action="take", item_id="brass_key"))

    # Try using brass_key in rocky_cove (no lock here)
    res2 = engine.execute_action(initial_state, Action(action="use", item_id="brass_key"))
    assert res2.success is False
    assert res2.reason_code == "NO_APPLICABLE_LOCK_HERE"


def test_successful_unlocking_and_bidirectional_passage(engine, initial_state):
    # Take brass_key
    engine.execute_action(initial_state, Action(action="take", item_id="brass_key"))
    # Move to cottage_porch
    engine.execute_action(initial_state, Action(action="move", direction="north"))
    engine.execute_action(initial_state, Action(action="move", direction="west"))

    # Unlock door
    res = engine.execute_action(initial_state, Action(action="use", item_id="brass_key"))
    assert res.success is True
    assert initial_state.doors["cottage_door"] is False
    assert initial_state.world_flags["cottage_door_unlocked"] is True
    assert "brass_key" in initial_state.inventory  # Key retained!

    # Move through unlocked door into keepers_cottage
    res_move = engine.execute_action(initial_state, Action(action="move", direction="west"))
    assert res_move.success is True
    assert initial_state.current_room == "keepers_cottage"

    # Move back east through door
    res_back = engine.execute_action(initial_state, Action(action="move", direction="east"))
    assert res_back.success is True
    assert initial_state.current_room == "cottage_porch"

    # Try using brass_key again on already unlocked door
    res_again = engine.execute_action(initial_state, Action(action="use", item_id="brass_key"))
    assert res_again.success is False
    assert res_again.reason_code == "DOOR_ALREADY_UNLOCKED"


def test_iron_door_lock_and_unlock(engine, initial_state):
    # Place iron_key in inventory (removing from cottage to preserve conservation)
    initial_state.room_items["keepers_cottage"].remove("iron_key")
    initial_state.inventory.append("iron_key")
    initial_state.current_room = "lighthouse_courtyard"

    # Initially iron_door is locked
    res_move = engine.execute_action(initial_state, Action(action="move", direction="north"))
    assert res_move.success is False
    assert res_move.reason_code == "DOOR_LOCKED"

    # Unlock iron_door
    res_unlock = engine.execute_action(initial_state, Action(action="use", item_id="iron_key"))
    assert res_unlock.success is True
    assert initial_state.doors["iron_door"] is False
    assert initial_state.world_flags["iron_door_unlocked"] is True

    # Now move north into tower_base
    res_move2 = engine.execute_action(initial_state, Action(action="move", direction="north"))
    assert res_move2.success is True
    assert initial_state.current_room == "tower_base"
