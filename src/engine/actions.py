"""Deterministic action execution handlers implementing RULES.md."""

from typing import Optional, Tuple
from src.models.world import World
from src.models.state import GameState
from src.models.actions import Action, ActionResult


def execute_move(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="move", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    direction = (action.direction or "").lower().strip()
    if not direction:
        return ActionResult(action="move", success=False, narration="No direction specified.", reason_code="MISSING_ARGUMENT")

    current_room = world.get_room(state.current_room)
    if not current_room:
        return ActionResult(action="move", success=False, narration="Invalid current room.", reason_code="INVALID_ROOM")

    # Find matching exit
    matching_exit = None
    for ex in current_room.exits:
        if ex.direction.lower() == direction:
            matching_exit = ex
            break

    if not matching_exit:
        return ActionResult(
            action="move",
            success=False,
            narration=f"You cannot go {direction} from here.",
            reason_code="NO_EXIT_IN_DIRECTION",
        )

    # Check door if gated
    if matching_exit.door_id:
        is_locked = state.doors.get(matching_exit.door_id, False)
        if is_locked:
            door = world.get_door(matching_exit.door_id)
            door_name = door.name if door else "door"
            return ActionResult(
                action="move",
                success=False,
                narration=f"The {door_name} is locked.",
                reason_code="DOOR_LOCKED",
            )

    # Move player
    state.current_room = matching_exit.target_room
    target_room = world.get_room(state.current_room)
    room_name = target_room.name if target_room else state.current_room
    room_desc = target_room.description if target_room else ""

    return ActionResult(
        action="move",
        success=True,
        narration=f"You move {direction} to {room_name}.\n{room_desc}",
        data={"room_id": state.current_room},
    )


def execute_take(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="take", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    item_id = (action.item_id or "").strip()
    if not item_id:
        return ActionResult(action="take", success=False, narration="No item specified to take.", reason_code="MISSING_ARGUMENT")

    floor_items = state.room_items.get(state.current_room, [])
    if item_id not in floor_items:
        return ActionResult(
            action="take",
            success=False,
            narration=f"There is no '{item_id}' here to take.",
            reason_code="ITEM_NOT_IN_ROOM",
        )

    item = world.get_item(item_id)
    if not item:
        return ActionResult(action="take", success=False, narration="Unknown item.", reason_code="ITEM_NOT_IN_ROOM")

    # Check portability
    if not item.portable:
        if item_id == "ancient_anchor":
            # Razor-sharp barnacle hazard
            state.health = max(0, state.health - 1)
            hazard_msg = "You strain against the ancient anchor, but sharp barnacles slash your hands for 1 damage."
            if state.health == 0:
                state.world_flags["game_over"] = True
                state.world_flags["game_won"] = False
                hazard_msg += " You succumb to your injuries. The game is over."
            return ActionResult(
                action="take",
                success=False,
                narration=hazard_msg,
                reason_code="ITEM_NOT_PORTABLE_HAZARD",
                data={"health": state.health},
            )
        return ActionResult(
            action="take",
            success=False,
            narration=f"The {item.name} is too heavy and cannot be taken.",
            reason_code="ITEM_NOT_PORTABLE",
        )

    # Check inventory capacity
    if len(state.inventory) >= state.inventory_capacity:
        return ActionResult(
            action="take",
            success=False,
            narration=f"Your inventory is full (capacity {state.inventory_capacity}).",
            reason_code="INVENTORY_FULL",
        )

    # Success: take item
    state.room_items[state.current_room].remove(item_id)
    state.inventory.append(item_id)

    return ActionResult(
        action="take",
        success=True,
        narration=f"You take the {item.name}.",
        data={"item_id": item_id, "inventory_count": len(state.inventory)},
    )


def execute_drop(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="drop", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    item_id = (action.item_id or "").strip()
    if not item_id:
        return ActionResult(action="drop", success=False, narration="No item specified to drop.", reason_code="MISSING_ARGUMENT")

    if item_id not in state.inventory:
        return ActionResult(
            action="drop",
            success=False,
            narration=f"You are not carrying '{item_id}'.",
            reason_code="ITEM_NOT_IN_INVENTORY",
        )

    item = world.get_item(item_id)
    item_name = item.name if item else item_id

    state.inventory.remove(item_id)
    if state.current_room not in state.room_items:
        state.room_items[state.current_room] = []
    state.room_items[state.current_room].append(item_id)

    return ActionResult(
        action="drop",
        success=True,
        narration=f"You drop the {item_name}.",
        data={"item_id": item_id, "inventory_count": len(state.inventory)},
    )


def execute_use(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="use", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    item_id = (action.item_id or "").strip()
    if not item_id:
        return ActionResult(action="use", success=False, narration="No item specified to use.", reason_code="MISSING_ARGUMENT")

    # STRICT PRECEDENCE FOR ALL ITEMS: Check inventory possession first!
    if item_id not in state.inventory:
        return ActionResult(
            action="use",
            success=False,
            narration=f"You do not possess the '{item_id}'.",
            reason_code="ITEM_NOT_IN_INVENTORY",
        )

    # 1. Brass Key
    if item_id == "brass_key":
        if state.current_room not in ("cottage_porch", "keepers_cottage"):
            return ActionResult(
                action="use",
                success=False,
                narration="There is no lock here that fits the brass key.",
                reason_code="NO_APPLICABLE_LOCK_HERE",
            )
        if not state.doors.get("cottage_door", True):
            return ActionResult(
                action="use",
                success=False,
                narration="The cottage door is already unlocked.",
                reason_code="DOOR_ALREADY_UNLOCKED",
            )
        state.doors["cottage_door"] = False
        state.world_flags["cottage_door_unlocked"] = True
        return ActionResult(
            action="use",
            success=True,
            narration="You turn the brass key in the cottage door deadbolt. With a solid click, the door unlocks.",
            data={"door_id": "cottage_door", "unlocked": True},
        )

    # 2. Iron Key
    if item_id == "iron_key":
        if state.current_room not in ("lighthouse_courtyard", "tower_base"):
            return ActionResult(
                action="use",
                success=False,
                narration="There is no lock here that fits the heavy iron key.",
                reason_code="NO_APPLICABLE_LOCK_HERE",
            )
        if not state.doors.get("iron_door", True):
            return ActionResult(
                action="use",
                success=False,
                narration="The reinforced iron door is already unlocked.",
                reason_code="DOOR_ALREADY_UNLOCKED",
            )
        state.doors["iron_door"] = False
        state.world_flags["iron_door_unlocked"] = True
        return ActionResult(
            action="use",
            success=True,
            narration="You insert the heavy iron key into the massive tumbler. The heavy iron door unlocks smoothly.",
            data={"door_id": "iron_door", "unlocked": True},
        )

    # 3. Medicinal Salve
    if item_id == "medicinal_salve":
        if state.health >= state.max_health:
            return ActionResult(
                action="use",
                success=False,
                narration="Your health is already at its maximum.",
                reason_code="HEALTH_ALREADY_MAXIMUM",
            )
        state.health = min(state.max_health, state.health + 3)
        state.inventory.remove("medicinal_salve")
        state.consumed_items.append("medicinal_salve")
        return ActionResult(
            action="use",
            success=True,
            narration=f"You apply the medicinal salve to your scratches and bruises. You recover health (now {state.health}/{state.max_health}).",
            data={"health": state.health, "consumed": True},
        )

    # 4. Lens Cloth
    if item_id == "lens_cloth":
        if state.current_room != "lantern_room":
            return ActionResult(
                action="use",
                success=False,
                narration="There is nothing delicate or optical to clean here.",
                reason_code="USE_INVALID_LOCATION",
            )
        if state.world_flags.get("lens_cleaned", False):
            return ActionResult(
                action="use",
                success=False,
                narration="The Fresnel lens is already clean and gleaming.",
                reason_code="LENS_ALREADY_CLEANED",
            )
        state.world_flags["lens_cleaned"] = True
        state.inventory.remove("lens_cloth")
        state.consumed_items.append("lens_cloth")
        return ActionResult(
            action="use",
            success=True,
            narration="You carefully buff the salt brine and soot from each crystal prism of the great Fresnel lens until it sparkles brilliantly. The cloth is now blackened with grease and discarded.",
            data={"lens_cleaned": True, "consumed": True},
        )

    # 5. Beacon Oil
    if item_id == "beacon_oil":
        if state.current_room != "lantern_room":
            return ActionResult(
                action="use",
                success=False,
                narration="There is no beacon reservoir to fuel here.",
                reason_code="USE_INVALID_LOCATION",
            )
        if not state.world_flags.get("lens_cleaned", False):
            return ActionResult(
                action="use",
                success=False,
                narration="The reservoir aperture is clogged with salt crust; clean the lens and apparatus first.",
                reason_code="LENS_NOT_CLEANED_YET",
            )
        if state.world_flags.get("reservoir_fueled", False):
            return ActionResult(
                action="use",
                success=False,
                narration="The burner reservoir is already filled with refined oil.",
                reason_code="RESERVOIR_ALREADY_FUELED",
            )
        state.world_flags["reservoir_fueled"] = True
        state.inventory.remove("beacon_oil")
        state.consumed_items.append("beacon_oil")
        return ActionResult(
            action="use",
            success=True,
            narration="You unseal the brass canister and pour the purified oil into the bronze burner reservoir. The wick drinks in the golden fluid.",
            data={"reservoir_fueled": True, "consumed": True},
        )

    # 6. Flint Striker (Strict Precedence: possession already verified above!)
    if item_id == "flint_striker":
        if state.current_room != "lantern_room":
            return ActionResult(
                action="use",
                success=False,
                narration="There is nothing to ignite with the flint striker here.",
                reason_code="USE_INVALID_LOCATION",
            )
        if state.world_flags.get("beacon_restored", False):
            return ActionResult(
                action="use",
                success=False,
                narration="The beacon is already burning brightly across the ocean.",
                reason_code="BEACON_ALREADY_RESTORED",
            )
        # Fuel check & premature hazard
        if not state.world_flags.get("reservoir_fueled", False):
            state.health = max(0, state.health - 2)
            hazard_msg = "You strike the flint against the dry, empty metal cradle. A flurry of hot sparks kicks back, painfully singeing your bare fingers for 2 damage!"
            if state.health == 0:
                state.world_flags["game_over"] = True
                state.world_flags["game_won"] = False
                hazard_msg += " The pain overwhelms you. The game is over."
            return ActionResult(
                action="use",
                success=False,
                narration=hazard_msg,
                reason_code="USE_FAILED_HAZARD",
                data={"health": state.health},
            )

        # Success: Beacon Restored!
        state.world_flags["beacon_restored"] = True
        state.world_flags["game_won"] = True
        state.world_flags["game_over"] = True
        return ActionResult(
            action="use",
            success=True,
            narration="You firmly strike the steel against the chert flint. A spray of brilliant white sparks catches the primed wick! A roar of radiant fire erupts inside the combustion chamber, multiplied tenfold by the crystal prisms of the Fresnel lens. A dazzling beam pierces through the stormy gale, sweeping across the dark waters to guide lost ships home!\n\nCONGRATULATIONS! You have restored The Last Beacon and won the game!",
            data={"beacon_restored": True, "game_won": True, "game_over": True},
        )

    # Non-usable items
    return ActionResult(
        action="use",
        success=False,
        narration=f"The '{item_id}' cannot be used in this manner.",
        reason_code="ITEM_CANNOT_BE_USED",
    )


def execute_talk(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="talk", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    npc_id = (action.npc_id or "").strip()
    if not npc_id:
        return ActionResult(action="talk", success=False, narration="No NPC specified to speak with.", reason_code="MISSING_ARGUMENT")

    npc = world.get_npc(npc_id)
    if not npc or npc.room != state.current_room:
        return ActionResult(
            action="talk",
            success=False,
            narration=f"'{npc_id}' is not here.",
            reason_code="NPC_NOT_IN_ROOM",
        )

    message = (action.message or "").strip()
    if not message:
        return ActionResult(
            action="talk",
            success=False,
            narration="You must provide a message to speak to the NPC.",
            reason_code="MISSING_ARGUMENT",
        )

    # Successful talk
    narration = f'{npc.name} says: "{npc.greeting}"'
    return ActionResult(
        action="talk",
        success=True,
        narration=narration,
        data={"npc_id": npc_id, "dialogue": npc.greeting},
    )


def execute_trade(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="trade", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    npc_id = (action.npc_id or "").strip()
    if not npc_id:
        return ActionResult(action="trade", success=False, narration="No shopkeeper NPC specified.", reason_code="MISSING_ARGUMENT")

    npc = world.get_npc(npc_id)
    if not npc or npc.room != state.current_room:
        return ActionResult(
            action="trade",
            success=False,
            narration=f"'{npc_id}' is not here to trade with.",
            reason_code="NPC_NOT_IN_ROOM",
        )

    if npc_id not in state.shop_stock:
        return ActionResult(
            action="trade",
            success=False,
            narration=f"{npc.name} does not run a trade shop.",
            reason_code="NPC_CANNOT_TRADE",
        )

    mode = (action.mode or "").lower().strip()
    if mode not in ("buy", "sell"):
        return ActionResult(
            action="trade",
            success=False,
            narration="Trade mode must be specified as 'buy' or 'sell'.",
            reason_code="INVALID_TRADE_MODE",
        )

    item_id = (action.item_id or "").strip()
    if not item_id:
        return ActionResult(action="trade", success=False, narration="No item specified to trade.", reason_code="MISSING_ARGUMENT")

    item = world.get_item(item_id)
    if not item:
        return ActionResult(action="trade", success=False, narration=f"Unknown item '{item_id}'.", reason_code="ITEM_NOT_FOUND")

    stock = state.shop_stock.get(npc_id, [])

    # Trade: BUY
    if mode == "buy":
        if item_id not in stock:
            return ActionResult(
                action="trade",
                success=False,
                narration=f"{npc.name} does not have '{item.name}' in stock.",
                reason_code="ITEM_NOT_IN_STOCK",
            )
        price = item.price or 0
        if state.coins < price:
            return ActionResult(
                action="trade",
                success=False,
                narration=f"You need {price} coins to buy {item.name}, but you only have {state.coins}.",
                reason_code="INSUFFICIENT_COINS",
            )
        if len(state.inventory) >= state.inventory_capacity:
            return ActionResult(
                action="trade",
                success=False,
                narration=f"Your inventory is full ({state.inventory_capacity} items max).",
                reason_code="INVENTORY_FULL",
            )

        # Execute buy
        state.coins -= price
        stock.remove(item_id)
        state.inventory.append(item_id)
        return ActionResult(
            action="trade",
            success=True,
            narration=f"You purchase the {item.name} from {npc.name} for {price} coins. (Coins left: {state.coins})",
            data={"mode": "buy", "item_id": item_id, "price": price, "coins": state.coins},
        )

    # Trade: SELL
    if mode == "sell":
        if item_id not in state.inventory:
            return ActionResult(
                action="trade",
                success=False,
                narration=f"You do not have '{item.name}' in your inventory to sell.",
                reason_code="ITEM_NOT_IN_INVENTORY",
            )
        buyback_price = item.buyback_price
        if buyback_price <= 0 or item_id in npc.buyback_rules.rejects_items:
            rejection_dialogue = npc.buyback_rules.rejection_dialogue
            return ActionResult(
                action="trade",
                success=False,
                narration=f'{npc.name} refuses: "{rejection_dialogue}"',
                reason_code="ITEM_NOT_PURCHASABLE_BY_SHOP",
            )

        # Execute sell
        state.coins += buyback_price
        state.inventory.remove(item_id)
        stock.append(item_id)
        return ActionResult(
            action="trade",
            success=True,
            narration=f"You sell the {item.name} to {npc.name} for {buyback_price} coins. (Coins now: {state.coins})",
            data={"mode": "sell", "item_id": item_id, "buyback_price": buyback_price, "coins": state.coins},
        )


def execute_look(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="look", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    target_id = (action.target_id or "").strip()

    # Room inspection
    if not target_id:
        room = world.get_room(state.current_room)
        if not room:
            return ActionResult(action="look", success=False, narration="Unknown room.", reason_code="INVALID_ROOM")

        lines = [f"=== {room.name} ===", room.description]

        # Visible exits
        exit_strs = []
        for ex in room.exits:
            door_status = ""
            if ex.door_id:
                is_locked = state.doors.get(ex.door_id, False)
                door_status = " [Locked]" if is_locked else " [Unlocked]"
            exit_strs.append(f"{ex.direction}{door_status}")
        lines.append("Exits: " + (", ".join(exit_strs) if exit_strs else "None"))

        # Items on floor
        items_on_floor = state.room_items.get(state.current_room, [])
        if items_on_floor:
            item_names = []
            for item_id in items_on_floor:
                itm = world.get_item(item_id)
                item_names.append(itm.name if itm else item_id)
            lines.append("Items here: " + ", ".join(item_names))

        # NPCs present
        npcs_here = [npc.name for npc in world.npcs if npc.room == state.current_room]
        if npcs_here:
            lines.append("People here: " + ", ".join(npcs_here))

        return ActionResult(action="look", success=True, narration="\n".join(lines), data={"room_id": state.current_room})

    # Target inspection: check items in room, inventory, NPCs, doors
    # 1. Item in inventory
    if target_id in state.inventory:
        item = world.get_item(target_id)
        if item:
            return ActionResult(action="look", success=True, narration=f"{item.name}: {item.description}")

    # 2. Item on floor
    if target_id in state.room_items.get(state.current_room, []):
        item = world.get_item(target_id)
        if item:
            return ActionResult(action="look", success=True, narration=f"{item.name}: {item.description}")

    # 3. NPC in room
    npc = world.get_npc(target_id)
    if npc and npc.room == state.current_room:
        return ActionResult(action="look", success=True, narration=f"{npc.name}: {npc.personality}")

    # 4. Door in room
    door = world.get_door(target_id)
    if door:
        is_locked = state.doors.get(door.id, False)
        status_str = "locked" if is_locked else "unlocked"
        return ActionResult(action="look", success=True, narration=f"{door.name} ({status_str}): {door.description}")

    return ActionResult(
        action="look",
        success=False,
        narration=f"You see no '{target_id}' here.",
        reason_code="TARGET_NOT_FOUND",
    )


def execute_inventory(state: GameState, world: World, action: Action) -> ActionResult:
    if state.world_flags.get("game_over", False):
        return ActionResult(action="inventory", success=False, narration="The game is already over.", reason_code="GAME_ALREADY_OVER")

    lines = [f"=== Inventory ({len(state.inventory)}/{state.inventory_capacity}) ==="]
    if not state.inventory:
        lines.append("Your pockets are empty.")
    else:
        for item_id in state.inventory:
            itm = world.get_item(item_id)
            name = itm.name if itm else item_id
            lines.append(f"- {name} ({item_id})")

    lines.append(f"Coins: {state.coins}")
    lines.append(f"Health: {state.health}/{state.max_health}")

    return ActionResult(
        action="inventory",
        success=True,
        narration="\n".join(lines),
        data={
            "inventory": state.inventory,
            "coins": state.coins,
            "health": state.health,
        },
    )
