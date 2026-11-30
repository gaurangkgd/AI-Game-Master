"""SQLite-backed session state storage and atomic turn logging."""

import uuid
from datetime import datetime, timezone
from typing import Optional, Tuple, List, Dict, Any
from sqlalchemy.orm import sessionmaker, Session

from src.models.world import World
from src.models.state import GameState
from src.engine.world_loader import create_initial_state
from src.db.models import SessionModel, TurnLogModel
from src.db.database import create_db_engine, create_session_factory, init_db


class SessionManager:
    """Manages active game sessions and turn logs in SQLite."""

    def __init__(
        self,
        session_factory: Optional[sessionmaker[Session]] = None,
        db_path: Optional[str] = None,
    ):
        if session_factory is None:
            engine = create_db_engine(db_path)
            init_db(engine)
            session_factory = create_session_factory(engine)
        self.session_factory = session_factory

    def create_session(
        self, world: World, session_id: Optional[str] = None
    ) -> Tuple[str, GameState]:
        sid = session_id or str(uuid.uuid4())
        state = create_initial_state(world)
        now = datetime.now(timezone.utc)

        with self.session_factory() as db:
            try:
                row = SessionModel(
                    session_id=sid,
                    game_state=state.model_dump(mode="json"),
                    created_at=now,
                    updated_at=now,
                )
                db.add(row)
                db.commit()
            except Exception:
                db.rollback()
                raise

        return sid, state.model_copy(deep=True)

    def get_session(self, session_id: str) -> Optional[GameState]:
        with self.session_factory() as db:
            row = db.get(SessionModel, session_id)
            if row is None:
                return None
            return GameState.model_validate(row.game_state)

    def set_session(self, session_id: str, state: GameState) -> None:
        with self.session_factory() as db:
            try:
                row = db.get(SessionModel, session_id)
                if row is None:
                    raise KeyError(f"Session '{session_id}' not found")
                row.game_state = state.model_dump(mode="json")
                row.updated_at = datetime.now(timezone.utc)
                db.commit()
            except Exception:
                db.rollback()
                raise

    def commit_turn(
        self,
        session_id: str,
        new_state: GameState,
        player_input: Optional[str],
        parsed_actions: List[Dict[str, Any]],
        execution_results: List[Dict[str, Any]],
        narration: str,
        success: bool,
        processing_time_ms: float,
    ) -> None:
        """Atomically updates session game_state and records a turn log in one transaction."""
        now = datetime.now(timezone.utc)
        with self.session_factory() as db:
            try:
                row = db.get(SessionModel, session_id)
                if row is None:
                    raise KeyError(f"Session '{session_id}' not found")

                row.game_state = new_state.model_dump(mode="json")
                row.updated_at = now

                turn_log = TurnLogModel(
                    session_id=session_id,
                    player_input=player_input,
                    parsed_actions=parsed_actions,
                    execution_results=execution_results,
                    narration=narration,
                    success=success,
                    timestamp=now,
                    processing_time_ms=processing_time_ms,
                )
                db.add(turn_log)
                db.commit()
            except Exception:
                db.rollback()
                raise

    def get_turn_logs(self, session_id: str) -> List[TurnLogModel]:
        with self.session_factory() as db:
            return (
                db.query(TurnLogModel)
                .filter(TurnLogModel.session_id == session_id)
                .order_by(TurnLogModel.id.asc())
                .all()
            )

    def delete_session(self, session_id: str) -> bool:
        with self.session_factory() as db:
            try:
                row = db.get(SessionModel, session_id)
                if row is None:
                    return False
                db.delete(row)
                db.commit()
                return True
            except Exception:
                db.rollback()
                raise

    def clear(self) -> None:
        with self.session_factory() as db:
            try:
                db.query(TurnLogModel).delete()
                db.query(SessionModel).delete()
                db.commit()
            except Exception:
                db.rollback()
                raise
