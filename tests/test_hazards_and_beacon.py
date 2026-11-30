import pytest
from src.models.actions import Action


def test_flint_striker_hazard_precedence(engine, initial_state):
    # Case 1: Player in lantern_room WITHOUT flint_striker -> ITEM_NOT_IN_INVENTORY, 0 damage!
    initial_state.current_room = "lantern_room"
    initial_state.health = 10
    assert "flint_striker" not in initial_state.inventory

    res1 = engine.execute_action(initial_state, Action(action="use", item_id="flint_striker"))
    assert res1.success is False
    assert res1.reason_code == "ITEM_NOT_IN_INVENTORY"
    assert initial_state.health == 10  # ZERO DAMAGE!

    # Case 2: Player has flint_striker, but is in rocky_cove (not lantern_room) -> USE_INVALID_LOCATION, 0 damage!
    initial_state.current_room = "rocky_cove"
    initial_state.inventory.append("flint_striker")
    initial_state.shop_stock["barnaby_the_chandler"].remove("flint_striker")

    res2 = engine.execute_action(initial_state, Action(action="use", item_id="flint_striker"))
    assert res2.success is False
    assert res2.reason_code == "USE_INVALID_LOCATION"
    assert initial_state.health == 10  # ZERO DAMAGE!

    # Case 3: Player has flint_striker, is in lantern_room, but reservoir is NOT fueled -> deals 2 damage!
    initial_state.current_room = "lantern_room"
    assert not initial_state.world_flags.get("reservoir_fueled", False)

    res3 = engine.execute_action(initial_state, Action(action="use", item_id="flint_striker"))
    assert res3.success is False
    assert res3.reason_code == "USE_FAILED_HAZARD"
    assert initial_state.health == 8  # Deals 2 damage!
    assert "flint_striker" in initial_state.inventory  # Retained


def test_hazard_leading_to_death_and_loss(engine, initial_state):
    initial_state.current_room = "lantern_room"
    initial_state.inventory.append("flint_striker")
    initial_state.shop_stock["barnaby_the_chandler"].remove("flint_striker")
    initial_state.health = 2  # Critical health

    res = engine.execute_action(initial_state, Action(action="use", item_id="flint_striker"))
    assert res.success is False
    assert res.reason_code == "USE_FAILED_HAZARD"
    assert initial_state.health == 0
    assert initial_state.world_flags["game_over"] is True
    assert initial_state.world_flags["game_won"] is False

    # Any subsequent action is rejected with GAME_ALREADY_OVER
    res_after = engine.execute_action(initial_state, Action(action="look"))
    assert res_after.success is False
    assert res_after.reason_code == "GAME_ALREADY_OVER"


def test_medicinal_salve_healing(engine, initial_state):
    initial_state.health = 6
    initial_state.inventory.append("medicinal_salve")
    initial_state.shop_stock["barnaby_the_chandler"].remove("medicinal_salve")

    res = engine.execute_action(initial_state, Action(action="use", item_id="medicinal_salve"))
    assert res.success is True
    assert initial_state.health == 9  # 6 + 3 = 9
    assert "medicinal_salve" not in initial_state.inventory
    assert "medicinal_salve" in initial_state.consumed_items

    # Heal again with another salve, capped at 10
    initial_state.inventory.append("medicinal_salve")
    initial_state.consumed_items.remove("medicinal_salve")
    res2 = engine.execute_action(initial_state, Action(action="use", item_id="medicinal_salve"))
    assert res2.success is True
    assert initial_state.health == 10  # Capped at 10

    # Try healing when already at max
    initial_state.inventory.append("medicinal_salve")
    res3 = engine.execute_action(initial_state, Action(action="use", item_id="medicinal_salve"))
    assert res3.success is False
    assert res3.reason_code == "HEALTH_ALREADY_MAXIMUM"
    assert initial_state.health == 10


def test_beacon_restoration_sequence_and_win(engine, initial_state):
    initial_state.current_room = "lantern_room"
    initial_state.inventory = ["lens_cloth", "beacon_oil", "flint_striker"]
    initial_state.room_items["keepers_cottage"].remove("lens_cloth")
    initial_state.shop_stock["barnaby_the_chandler"].remove("beacon_oil")
    initial_state.shop_stock["barnaby_the_chandler"].remove("flint_striker")

    # Step 1: Try pouring oil before cleaning lens -> rejected
    res_oil_early = engine.execute_action(initial_state, Action(action="use", item_id="beacon_oil"))
    assert res_oil_early.success is False
    assert res_oil_early.reason_code == "LENS_NOT_CLEANED_YET"

    # Step 2: Clean lens
    res_cloth = engine.execute_action(initial_state, Action(action="use", item_id="lens_cloth"))
    assert res_cloth.success is True
    assert initial_state.world_flags["lens_cleaned"] is True
    assert "lens_cloth" in initial_state.consumed_items

    # Step 3: Pour oil
    res_oil = engine.execute_action(initial_state, Action(action="use", item_id="beacon_oil"))
    assert res_oil.success is True
    assert initial_state.world_flags["reservoir_fueled"] is True
    assert "beacon_oil" in initial_state.consumed_items

    # Step 4: Strike flint
    res_strike = engine.execute_action(initial_state, Action(action="use", item_id="flint_striker"))
    assert res_strike.success is True
    assert initial_state.world_flags["beacon_restored"] is True
    assert initial_state.world_flags["game_won"] is True
    assert initial_state.world_flags["game_over"] is True

    # Step 5: Post-win commands rejected
    res_post = engine.execute_action(initial_state, Action(action="look"))
    assert res_post.success is False
    assert res_post.reason_code == "GAME_ALREADY_OVER"
