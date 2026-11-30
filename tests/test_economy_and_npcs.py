import pytest
from src.models.actions import Action


def test_npc_presence_validation(engine, initial_state):
    # Barnaby is in tackle_shop. Player starts in rocky_cove.
    res_talk = engine.execute_action(
        initial_state,
        Action(action="talk", npc_id="barnaby_the_chandler", message="hello"),
    )
    assert res_talk.success is False
    assert res_talk.reason_code == "NPC_NOT_IN_ROOM"

    res_trade = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="beacon_oil", mode="buy"),
    )
    assert res_trade.success is False
    assert res_trade.reason_code == "NPC_NOT_IN_ROOM"


def test_talk_with_npc_and_missing_argument(engine, initial_state):
    initial_state.current_room = "tackle_shop"

    # Missing message
    res_no_msg = engine.execute_action(
        initial_state,
        Action(action="talk", npc_id="barnaby_the_chandler", message=""),
    )
    assert res_no_msg.success is False
    assert res_no_msg.reason_code == "MISSING_ARGUMENT"

    # Valid talk
    res_talk = engine.execute_action(
        initial_state,
        Action(action="talk", npc_id="barnaby_the_chandler", message="Hello Barnaby!"),
    )
    assert res_talk.success is True
    assert "Barnaby the Chandler says" in res_talk.narration
    assert "Ahoy there, traveler!" in res_talk.narration


def test_trade_buying_with_sufficient_and_insufficient_coins(engine, initial_state):
    initial_state.current_room = "tackle_shop"
    # Player starts with 5 coins. beacon_oil costs 7 coins. flint_striker costs 4 coins.

    # Try buying beacon_oil (7 coins) with only 5 coins
    res_fail = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="beacon_oil", mode="buy"),
    )
    assert res_fail.success is False
    assert res_fail.reason_code == "INSUFFICIENT_COINS"
    assert initial_state.coins == 5
    assert "beacon_oil" not in initial_state.inventory
    assert "beacon_oil" in initial_state.shop_stock["barnaby_the_chandler"]

    # Buy flint_striker (4 coins) with 5 coins
    res_ok = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="flint_striker", mode="buy"),
    )
    assert res_ok.success is True
    assert initial_state.coins == 1  # 5 - 4 = 1
    assert "flint_striker" in initial_state.inventory
    assert "flint_striker" not in initial_state.shop_stock["barnaby_the_chandler"]


def test_trade_buying_out_of_stock_item(engine, initial_state):
    initial_state.current_room = "tackle_shop"
    initial_state.coins = 20

    res = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="brass_key", mode="buy"),
    )
    assert res.success is False
    assert res.reason_code == "ITEM_NOT_IN_STOCK"


def test_trade_buying_when_inventory_full(engine, initial_state):
    initial_state.current_room = "tackle_shop"
    initial_state.coins = 20
    initial_state.inventory = ["item1", "item2", "item3", "item4", "item5"]

    res = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="medicinal_salve", mode="buy"),
    )
    assert res.success is False
    assert res.reason_code == "INVENTORY_FULL"


def test_trade_selling_items_and_rejections(engine, initial_state):
    initial_state.current_room = "tackle_shop"
    initial_state.inventory = ["sea_amber", "brass_key"]
    initial_state.room_items["rocky_cove"].remove("sea_amber")
    initial_state.room_items["rocky_cove"].remove("brass_key")

    # Sell sea_amber (buyback price 4)
    res_sell = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="sea_amber", mode="sell"),
    )
    assert res_sell.success is True
    assert initial_state.coins == 9  # 5 + 4 = 9
    assert "sea_amber" not in initial_state.inventory
    assert "sea_amber" in initial_state.shop_stock["barnaby_the_chandler"]

    # Sell item not in inventory
    res_not_held = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="silver_locket", mode="sell"),
    )
    assert res_not_held.success is False
    assert res_not_held.reason_code == "ITEM_NOT_IN_INVENTORY"

    # Sell brass_key (Barnaby rejects keys)
    res_key = engine.execute_action(
        initial_state,
        Action(action="trade", npc_id="barnaby_the_chandler", item_id="brass_key", mode="sell"),
    )
    assert res_key.success is False
    assert res_key.reason_code == "ITEM_NOT_PURCHASABLE_BY_SHOP"
    assert "brass_key" in initial_state.inventory
