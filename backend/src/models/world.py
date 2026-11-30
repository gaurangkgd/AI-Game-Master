"""World configuration models representing the parsed world.yaml schema."""

from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class WorldMeta(BaseModel):
    title: str
    version: str
    description: str


class StartingState(BaseModel):
    room_id: str
    health: int = 10
    max_health: int = 10
    coins: int = 5
    inventory: List[str] = Field(default_factory=list)
    inventory_capacity: int = 5


class WinCondition(BaseModel):
    flag: str
    target_value: bool = True
    description: str


class DoorConnects(BaseModel):
    room_a: str
    direction_a_to_b: str
    room_b: str
    direction_b_to_a: str


class LockedDoor(BaseModel):
    id: str
    name: str
    description: str
    required_key: str
    initially_locked: bool = True
    connects: DoorConnects


class Exit(BaseModel):
    direction: str
    target_room: str
    door_id: Optional[str] = None


class Room(BaseModel):
    id: str
    name: str
    description: str
    exits: List[Exit] = Field(default_factory=list)
    items: List[str] = Field(default_factory=list)


class Item(BaseModel):
    id: str
    name: str
    description: str
    portable: bool = True
    initial_location: str
    price: Optional[int] = None
    buyback_price: int = 0
    consumable: bool = False


class NPCBuybackRules(BaseModel):
    accepts_items: List[str] = Field(default_factory=list)
    rejects_items: List[str] = Field(default_factory=list)
    rejection_dialogue: str


class NPC(BaseModel):
    id: str
    name: str
    room: str
    personality: str
    greeting: str
    stock: List[str] = Field(default_factory=list)
    buyback_rules: NPCBuybackRules


class World(BaseModel):
    meta: WorldMeta
    starting_state: StartingState
    world_flags: Dict[str, bool]
    win_condition: WinCondition
    locked_doors: List[LockedDoor] = Field(default_factory=list)
    rooms: List[Room] = Field(default_factory=list)
    items: List[Item] = Field(default_factory=list)
    npcs: List[NPC] = Field(default_factory=list)

    def get_room(self, room_id: str) -> Optional[Room]:
        for room in self.rooms:
            if room.id == room_id:
                return room
        return None

    def get_item(self, item_id: str) -> Optional[Item]:
        for item in self.items:
            if item.id == item_id:
                return item
        return None

    def get_door(self, door_id: str) -> Optional[LockedDoor]:
        for door in self.locked_doors:
            if door.id == door_id:
                return door
        return None

    def get_npc(self, npc_id: str) -> Optional[NPC]:
        for npc in self.npcs:
            if npc.id == npc_id:
                return npc
        return None
