"""Game state invariants validation."""

from typing import List
from src.models.world import World
from src.models.state import GameState


class InvariantViolationError(Exception):
    """Raised when a core game invariant is violated."""
    pass


def check_invariants(state: GameState, world: World) -> None:
    """Central invariant check run after every successful state-changing action.
    
    Verifies:
    1. Health bounds: 0 <= health <= max_health
    2. Coin non-negativity: coins >= 0
    3. Inventory capacity: len(inventory) <= inventory_capacity (5)
    4. Room validity: current_room is a valid room in world
    5. Item conservation: every item exists in exactly one location
       (room floor, player inventory, shopkeeper stock, or consumed set)
    6. Door flag consistency
    7. Game over / win condition consistency
    """
    # 1. Health bounds
    if not (0 <= state.health <= state.max_health):
        raise InvariantViolationError(
            f"Health {state.health} out of bounds [0, {state.max_health}]"
        )

    # 2. Coin non-negativity
    if state.coins < 0:
        raise InvariantViolationError(f"Coins balance cannot be negative: {state.coins}")

    # 3. Inventory capacity
    if len(state.inventory) > state.inventory_capacity:
        raise InvariantViolationError(
            f"Inventory count {len(state.inventory)} exceeds capacity {state.inventory_capacity}"
        )

    # 4. Room validity
    room_ids = {r.id for r in world.rooms}
    if state.current_room not in room_ids:
        raise InvariantViolationError(f"Current room '{state.current_room}' is not a valid room")

    # 5. Item conservation
    all_world_item_ids = {i.id for i in world.items}
    item_locations = {item_id: [] for item_id in all_world_item_ids}

    # Floor items
    for room_id, items in state.room_items.items():
        for item_id in items:
            if item_id in item_locations:
                item_locations[item_id].append(f"room:{room_id}")
            else:
                raise InvariantViolationError(f"Unknown item '{item_id}' on floor of {room_id}")

    # Inventory
    for item_id in state.inventory:
        if item_id in item_locations:
            item_locations[item_id].append("inventory")
        else:
            raise InvariantViolationError(f"Unknown item '{item_id}' in player inventory")

    # Shopkeeper stock
    for npc_id, stock in state.shop_stock.items():
        for item_id in stock:
            if item_id in item_locations:
                item_locations[item_id].append(f"shop_stock:{npc_id}")
            else:
                raise InvariantViolationError(f"Unknown item '{item_id}' in shop stock of {npc_id}")

    # Consumed items
    for item_id in state.consumed_items:
        if item_id in item_locations:
            item_locations[item_id].append("consumed")
        else:
            raise InvariantViolationError(f"Unknown item '{item_id}' in consumed items")

    # Verify each item exists exactly once
    for item_id, locs in item_locations.items():
        if len(locs) == 0:
            raise InvariantViolationError(f"Item conservation violated: Item '{item_id}' vanished from the world")
        elif len(locs) > 1:
            raise InvariantViolationError(
                f"Item conservation violated: Item '{item_id}' duplicated in multiple locations: {locs}"
            )

    # 6. Door and flag consistency
    if "cottage_door" in state.doors and not state.doors["cottage_door"]:
        if not state.world_flags.get("cottage_door_unlocked", False):
            raise InvariantViolationError("cottage_door is unlocked but cottage_door_unlocked flag is False")

    if "iron_door" in state.doors and not state.doors["iron_door"]:
        if not state.world_flags.get("iron_door_unlocked", False):
            raise InvariantViolationError("iron_door is unlocked but iron_door_unlocked flag is False")

    # 7. Win/Loss consistency
    if state.health == 0:
        if not state.world_flags.get("game_over", False):
            raise InvariantViolationError("Health is 0 but game_over flag is False")
        if state.world_flags.get("game_won", False):
            raise InvariantViolationError("Health is 0 but game_won flag is True")

    if state.world_flags.get("beacon_restored", False):
        if not state.world_flags.get("game_won", False):
            raise InvariantViolationError("Beacon restored but game_won flag is False")
        if not state.world_flags.get("game_over", False):
            raise InvariantViolationError("Beacon restored but game_over flag is False")
