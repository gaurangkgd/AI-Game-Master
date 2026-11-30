"""Action models and API request/response contracts."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from src.models.state import GameState


class Action(BaseModel):
    action: str  # "move", "take", "drop", "use", "talk", "trade", "look", "inventory"
    direction: Optional[str] = None
    item_id: Optional[str] = None
    target_id: Optional[str] = None
    npc_id: Optional[str] = None
    message: Optional[str] = None
    mode: Optional[str] = None  # "buy" or "sell"


class ActionResult(BaseModel):
    action: str
    success: bool
    narration: str
    reason_code: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class TurnRequest(BaseModel):
    session_id: Optional[str] = None
    command: Optional[str] = None
    input: Optional[str] = None
    actions: Optional[List[Action]] = None


class TurnResponse(BaseModel):
    session_id: str
    success: bool
    actions_executed: List[ActionResult] = Field(default_factory=list)
    error: Optional[str] = None
    reason_code: Optional[str] = None
    needs_clarification: bool = False
    state: GameState
    narration: str
    game_over: bool = False
    game_won: bool = False


class NewGameRequest(BaseModel):
    session_id: Optional[str] = None


class NewGameResponse(BaseModel):
    session_id: str
    state: GameState
    narration: str
    game_over: bool = False
    game_won: bool = False


class HealthResponse(BaseModel):
    ok: bool = True
    status: str
    title: str
    version: str
