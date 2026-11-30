"""Runtime game state models."""

from typing import List, Dict
from pydantic import BaseModel, Field


class GameState(BaseModel):
    current_room: str
    health: int
    max_health: int = 10
    coins: int
    inventory: List[str] = Field(default_factory=list)
    inventory_capacity: int = 5
    room_items: Dict[str, List[str]] = Field(default_factory=dict)
    doors: Dict[str, bool] = Field(default_factory=dict)  # door_id -> is_locked
    shop_stock: Dict[str, List[str]] = Field(default_factory=dict)  # npc_id -> stock
    world_flags: Dict[str, bool] = Field(default_factory=dict)
    consumed_items: List[str] = Field(default_factory=list)
