"""World YAML loading and state initialization."""

import os
import yaml
from src.models.world import World
from src.models.state import GameState


def load_world(yaml_path: str = "world/world.yaml") -> World:
    if not os.path.exists(yaml_path):
        raise FileNotFoundError(f"World YAML file not found at: {yaml_path}")

    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return World.model_validate(data)


def create_initial_state(world: World) -> GameState:
    return GameState(
        current_room=world.starting_state.room_id,
        health=world.starting_state.health,
        max_health=world.starting_state.max_health,
        coins=world.starting_state.coins,
        inventory=list(world.starting_state.inventory),
        inventory_capacity=world.starting_state.inventory_capacity,
        room_items={room.id: list(room.items) for room in world.rooms},
        doors={door.id: door.initially_locked for door in world.locked_doors},
        shop_stock={npc.id: list(npc.stock) for npc in world.npcs},
        world_flags=dict(world.world_flags),
        consumed_items=[],
    )
