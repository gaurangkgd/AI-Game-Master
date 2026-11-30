"""Session state storage for game instances."""

import uuid
from typing import Dict, Optional, Tuple
from src.models.world import World
from src.models.state import GameState
from src.engine.world_loader import create_initial_state


class SessionManager:
    """Manages active game sessions in memory."""

    def __init__(self):
        self._sessions: Dict[str, GameState] = {}

    def create_session(
        self, world: World, session_id: Optional[str] = None
    ) -> Tuple[str, GameState]:
        sid = session_id or str(uuid.uuid4())
        state = create_initial_state(world)
        self._sessions[sid] = state
        return sid, state

    def get_session(self, session_id: str) -> Optional[GameState]:
        return self._sessions.get(session_id)

    def set_session(self, session_id: str, state: GameState) -> None:
        self._sessions[session_id] = state

    def delete_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def clear(self) -> None:
        self._sessions.clear()
