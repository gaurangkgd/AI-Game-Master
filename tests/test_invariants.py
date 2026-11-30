import pytest
from src.engine.invariants import check_invariants, InvariantViolationError


def test_initial_state_satisfies_all_invariants(initial_state, world):
    # Should not raise any exception
    check_invariants(initial_state, world)


def test_invariant_detects_health_out_of_bounds(initial_state, world):
    initial_state.health = 11
    with pytest.raises(InvariantViolationError, match="Health 11 out of bounds"):
        check_invariants(initial_state, world)

    initial_state.health = -1
    with pytest.raises(InvariantViolationError, match="Health -1 out of bounds"):
        check_invariants(initial_state, world)


def test_invariant_detects_negative_coins(initial_state, world):
    initial_state.coins = -1
    with pytest.raises(InvariantViolationError, match="Coins balance cannot be negative"):
        check_invariants(initial_state, world)


def test_invariant_detects_inventory_overflow(initial_state, world):
    initial_state.inventory = ["item1", "item2", "item3", "item4", "item5", "item6"]
    with pytest.raises(InvariantViolationError, match="Inventory count 6 exceeds capacity 5"):
        check_invariants(initial_state, world)


def test_invariant_detects_vanished_item(initial_state, world):
    # Remove brass_key completely
    initial_state.room_items["rocky_cove"].remove("brass_key")
    with pytest.raises(InvariantViolationError, match="Item 'brass_key' vanished"):
        check_invariants(initial_state, world)


def test_invariant_detects_duplicated_item(initial_state, world):
    # Duplicate sea_amber into inventory while still in room
    initial_state.inventory.append("sea_amber")
    with pytest.raises(InvariantViolationError, match="Item 'sea_amber' duplicated in multiple locations"):
        check_invariants(initial_state, world)


def test_invariant_detects_door_flag_mismatch(initial_state, world):
    # Door is unlocked, but flag is False
    initial_state.doors["cottage_door"] = False
    initial_state.world_flags["cottage_door_unlocked"] = False
    with pytest.raises(InvariantViolationError, match="cottage_door is unlocked but cottage_door_unlocked flag is False"):
        check_invariants(initial_state, world)


def test_invariant_detects_invalid_room(initial_state, world):
    initial_state.current_room = "non_existent_room"
    with pytest.raises(InvariantViolationError, match="Current room 'non_existent_room' is not a valid room"):
        check_invariants(initial_state, world)
