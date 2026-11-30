"""FastAPI API routes for AI Game Master with TurnOrchestrator and SQLite persistence."""

import json
import time
from typing import Optional
from fastapi import APIRouter, HTTPException
from src.models.world import World
from src.models.actions import (
    TurnRequest,
    TurnResponse,
    NewGameRequest,
    NewGameResponse,
    HealthResponse,
)
from src.engine.rule_engine import DeterministicRuleEngine
from src.engine.orchestrator import TurnOrchestrator
from src.api.session import SessionManager
from src.llm.parser import ActionParser
from src.llm.narrator import NarrationGenerator
from src.llm.client import LLMError


def create_api_router(
    world: World,
    session_manager: SessionManager,
    action_parser: Optional[ActionParser] = None,
    narrator: Optional[NarrationGenerator] = None,
) -> APIRouter:
    router = APIRouter(prefix="/api")
    rule_engine = DeterministicRuleEngine(world)
    orchestrator = TurnOrchestrator(
        world=world,
        rule_engine=rule_engine,
        action_parser=action_parser,
        narrator=narrator,
    )

    @router.get("/health", response_model=HealthResponse)
    def health_check():
        return HealthResponse(
            ok=True,
            status="healthy",
            title=world.meta.title,
            version=world.meta.version,
        )

    @router.post("/new", response_model=NewGameResponse)
    def new_game(request: NewGameRequest = None):
        sid_req = request.session_id if request else None
        session_id, state = session_manager.create_session(world, sid_req)

        start_room = world.get_room(state.current_room)
        room_name = start_room.name if start_room else state.current_room
        room_desc = start_room.description if start_room else ""
        welcome_narration = (
            f"Welcome to {world.meta.title}!\n\n"
            f"=== {room_name} ===\n{room_desc}\n\n"
            "The ancient coastal beacon has been extinguished by a ferocious storm. "
            "Explore the lighthouse complex, gather supplies, solve the puzzles, and restore the beacon!"
        )

        return NewGameResponse(
            session_id=session_id,
            state=state,
            narration=welcome_narration,
            game_over=state.world_flags.get("game_over", False),
            game_won=state.world_flags.get("game_won", False),
        )

    @router.post("/turn", response_model=TurnResponse)
    def player_turn(request: TurnRequest):
        if not request.session_id:
            raise HTTPException(status_code=400, detail="session_id is required")

        state = session_manager.get_session(request.session_id)
        if not state:
            raise HTTPException(
                status_code=404,
                detail=f"Session '{request.session_id}' not found. Please start a new game via POST /api/new.",
            )

        command_text = request.command if request.command is not None else request.input

        start_time = time.perf_counter()
        try:
            turn_response, should_commit, parsed_actions = orchestrator.process_turn(
                session_id=request.session_id,
                original_state=state,
                command=command_text,
                actions=request.actions,
            )
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=500, detail=f"Internal orchestration error: {str(exc)}"
            ) from exc

        turn_response.needs_clarification = turn_response.reason_code == "AMBIGUOUS_COMMAND"
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)

        if should_commit:
            player_input = (
                command_text
                if command_text is not None
                else json.dumps([a.model_dump(mode="json") for a in (request.actions or [])])
            )
            try:
                session_manager.commit_turn(
                    session_id=request.session_id,
                    new_state=turn_response.state,
                    player_input=player_input,
                    parsed_actions=[a.model_dump(mode="json") for a in parsed_actions],
                    execution_results=[
                        r.model_dump(mode="json") for r in turn_response.actions_executed
                    ],
                    narration=turn_response.narration,
                    success=turn_response.success,
                    processing_time_ms=elapsed_ms,
                )
            except Exception as exc:
                raise HTTPException(
                    status_code=500, detail=f"Database persistence error: {str(exc)}"
                ) from exc

        return turn_response

    return router
