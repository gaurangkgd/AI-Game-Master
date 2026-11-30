"""FastAPI API routes for AI Game Master with LLM Action Parsing and Narration."""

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
from src.engine.adapter import parse_commands
from src.api.session import SessionManager
from src.llm.parser import ActionParser
from src.llm.narrator import NarrationGenerator


def create_api_router(
    world: World,
    session_manager: SessionManager,
    action_parser: Optional[ActionParser] = None,
    narrator: Optional[NarrationGenerator] = None,
) -> APIRouter:
    router = APIRouter(prefix="/api")
    rule_engine = DeterministicRuleEngine(world)

    @router.get("/health", response_model=HealthResponse)
    def health_check():
        return HealthResponse(
            status="healthy",
            title=world.meta.title,
            version=world.meta.version,
        )

    @router.post("/new", response_model=NewGameResponse)
    def new_game(request: NewGameRequest = None):
        sid_req = request.session_id if request else None
        session_id, state = session_manager.create_session(world, sid_req)

        # Initial room welcome narration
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

        # 1. Structured actions supplied directly (bypasses parser, preserves regression contract)
        if request.actions is not None:
            turn_response = rule_engine.execute_turn(
                state=state, actions=request.actions, session_id=request.session_id
            )
            session_manager.set_session(request.session_id, turn_response.state)
            return turn_response

        # 2. Natural-language command string supplied
        command_str = (request.command or "").strip()
        if not command_str:
            return TurnResponse(
                session_id=request.session_id,
                success=False,
                error="Empty command provided.",
                reason_code="MISSING_ARGUMENT",
                state=state,
                narration="Please provide a command.",
                game_over=state.world_flags.get("game_over", False),
                game_won=state.world_flags.get("game_won", False),
            )

        # If LLM action parser is available, use it
        actions_to_run = []
        if action_parser is not None:
            # Snapshot state copy in case of any failure (state must remain strictly unchanged)
            parse_result = action_parser.parse(command_str, state)

            if parse_result.status == "clarification":
                # Intent or arguments ambiguous: preserve state completely and return clarification
                return TurnResponse(
                    session_id=request.session_id,
                    success=False,
                    error=parse_result.clarification_message,
                    reason_code="AMBIGUOUS_COMMAND",
                    state=state,
                    narration=parse_result.clarification_message or "Could you please clarify your command?",
                    game_over=state.world_flags.get("game_over", False),
                    game_won=state.world_flags.get("game_won", False),
                )

            if parse_result.status == "error":
                # LLM failed, timed out, unreachable, or returned malformed JSON: preserve state!
                return TurnResponse(
                    session_id=request.session_id,
                    success=False,
                    error=parse_result.error,
                    reason_code="LLM_ERROR",
                    state=state,
                    narration=f"Unable to process input: {parse_result.error}",
                    game_over=state.world_flags.get("game_over", False),
                    game_won=state.world_flags.get("game_won", False),
                )

            actions_to_run = parse_result.actions
        else:
            # Fallback to deterministic simple command adapter
            actions_to_run = parse_commands(command_str)

        # 3. Execute validated actions in deterministic engine
        turn_response = rule_engine.execute_turn(
            state=state, actions=actions_to_run, session_id=request.session_id
        )

        # 4. Generate verified narration
        if narrator is not None:
            turn_response.narration = narrator.narrate(
                executed_results=turn_response.actions_executed,
                state=state,
                fallback_narration=turn_response.narration,
            )

        # 5. Persist mutated state
        session_manager.set_session(request.session_id, turn_response.state)

        return turn_response

    return router
