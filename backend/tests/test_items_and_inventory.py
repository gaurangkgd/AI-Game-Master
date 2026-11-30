import pytest
from src.models.actions import Action


def test_take_and_drop_item(engine, initial_state):
    # Take brass_key
    res_take = engine.execute_action(initial_state, Action(action="take", item_id="brass_key"))
    assert res_take.success is True
    assert "brass_key" in initial_state.inventory
    assert "brass_key" not in initial_state.room_items["rocky_cove"]

    # Drop brass_key
    res_drop = engine.execute_action(initial_state, Action(action="drop", item_id="brass_key"))
    assert res_drop.success is True
    assert "brass_key" not in initial_state.inventory
    assert "brass_key" in initial_state.room_items["rocky_cove"]

    # Drop item not held
    res_drop_again = engine.execute_action(initial_state, Action(action="drop", item_id="brass_key"))
    assert res_drop_again.success is False
    assert res_drop_again.reason_code == "ITEM_NOT_IN_INVENTORY"


def test_take_item_not_in_room(engine, initial_state):
    res = engine.execute_action(initial_state, Action(action="take", item_id="iron_key"))
    assert res.success is False
    assert res.reason_code == "ITEM_NOT_IN_ROOM"


def test_inventory_capacity_limit(engine, initial_state):
    # Initial state inventory is empty, capacity 5
    # Add 5 items
    initial_state.inventory = ["item1", "item2", "item3", "item4", "item5"]
    # Replace valid items for inventory conservation in this test fixture:
    initial_state.inventory = ["brass_key", "sea_amber", "driftwood_carving", "copper_chisel", "silver_locket"]
    initial_state.room_items["rocky_cove"] = ["iron_key", "ancient_anchor"]
    initial_state.room_items["bluff_path"] = []
    initial_state.room_items["cottage_porch"] = []
    initial_state.room_items["keepers_cottage"] = ["lens_cloth"]

    # Try to take 6th item
    res = engine.execute_action(initial_state, Action(action="take", item_id="iron_key"))
    assert res.success is False
    assert res.reason_code == "INVENTORY_FULL"
    assert len(initial_state.inventory) == 5


def test_non_portable_ancient_anchor_hazard(engine, initial_state):
    assert initial_state.health == 10
    # Try to take ancient_anchor
    res = engine.execute_action(initial_state, Action(action="take", item_id="ancient_anchor"))
    assert res.success is False
    assert res.reason_code == "ITEM_NOT_PORTABLE_HAZARD"
    assert initial_state.health == 9  # Took 1 damage!
    assert "ancient_anchor" in initial_state.room_items["rocky_cove"]
    assert "ancient_anchor" not in initial_state.inventory


def test_look_and_inventory_commands(engine, initial_state):
    # Look at room
    res_look = engine.execute_action(initial_state, Action(action="look"))
    assert res_look.success is True
    assert "Rocky Cove" in res_look.narration
    assert "Tarnished Brass Key" in res_look.narration

    # Look at target item on floor
    res_item = engine.execute_action(initial_state, Action(action="look", target_id="sea_amber"))
    assert res_item.success is True
    assert "Rough Sea Amber" in res_item.narration

    # Look at non-existent target
    res_none = engine.execute_action(initial_state, Action(action="look", target_id="non_existent"))
    assert res_none.success is False
    assert res_none.reason_code == "TARGET_NOT_FOUND"

    # Inventory action
    res_inv = engine.execute_action(initial_state, Action(action="inventory"))
    assert res_inv.success is True
    assert "pockets are empty" in res_inv.narration
    assert "Coins: 5" in res_inv.narration
    assert "Health: 10/10" in res_inv.narration
