"""Turn orchestration layer coordinating parsing, validation, rule execution, and narration."""

from typing import Optional, List, Tuple
from src.models.world import World
from src.models.state import GameState
from src.models.actions import Action, TurnResponse
from src.engine.rule_engine import DeterministicRuleEngine
from src.engine.adapter import parse_commands
from src.llm.parser import ActionParser
from src.llm.narrator import NarrationGenerator
from src.llm.client import LLMUnavailableError, LLMTimeoutError


class TurnOrchestrator:
    """Coordinates a single game turn with transaction-safe state handling."""

    def __init__(
        self,
        world: World,
        rule_engine: DeterministicRuleEngine,
        action_parser: Optional[ActionParser] = None,
        narrator: Optional[NarrationGenerator] = None,
    ):
        self.world = world
        self.rule_engine = rule_engine
        self.action_parser = action_parser
        self.narrator = narrator

    def process_turn(
        self,
        session_id: str,
        original_state: GameState,
        command: Optional[str] = None,
        actions: Optional[List[Action]] = None,
    ) -> Tuple[TurnResponse, bool, List[Action]]:
        """Executes a turn against a deep copy of original_state.

        Returns (TurnResponse, should_commit, parsed_actions).
        If an LLM service error or unexpected exception occurs, raises so the caller
        can return an appropriate error without committing any state changes.
        """
        working_state = original_state.model_copy(deep=True)

        # Reject any turn if the game has already ended
        if working_state.world_flags.get("game_over", False):
            return (
                TurnResponse(
                    session_id=session_id,
                    success=False,
                    error="The game is already over.",
                    reason_code="GAME_ALREADY_OVER",
                    state=original_state,
                    narration="The game is already over. Start a new game to play again.",
                    game_over=True,
                    game_won=original_state.world_flags.get("game_won", False),
                ),
                False,
                [],
            )

        # 1. Direct structured-action path (bypasses NL parser)
        if actions is not None:
            validated_actions = [Action.model_validate(a) for a in actions]
            turn_response = self.rule_engine.execute_turn(
                state=working_state, actions=validated_actions, session_id=session_id
            )
            return turn_response, True, validated_actions

        # 2. Natural-language command path
        command_str = (command or "").strip()
        if not command_str:
            return (
                TurnResponse(
                    session_id=session_id,
                    success=False,
                    error="Empty command provided.",
                    reason_code="MISSING_ARGUMENT",
                    state=original_state,
                    narration="Please provide a command.",
                    game_over=False,
                    game_won=False,
                ),
                False,
                [],
            )

        if self.action_parser is not None:
            parse_result = self.action_parser.parse(command_str, working_state)

            if parse_result.status == "clarification":
                return (
                    TurnResponse(
                        session_id=session_id,
                        success=False,
                        error=parse_result.clarification_message,
                        reason_code="AMBIGUOUS_COMMAND",
                        state=original_state,
                        narration=parse_result.clarification_message
                        or "Could you please clarify your command?",
                        game_over=False,
                        game_won=False,
                    ),
                    False,
                    [],
                )

            if parse_result.status == "error":
                if parse_result.is_service_unavailable:
                    raise LLMUnavailableError(parse_result.error or "LLM service unavailable.")
                return (
                    TurnResponse(
                        session_id=session_id,
                        success=False,
                        error=parse_result.error,
                        reason_code="LLM_ERROR",
                        state=original_state,
                        narration=f"Unable to process input: {parse_result.error}",
                        game_over=False,
                        game_won=False,
                    ),
                    False,
                    [],
                )

            actions_to_run = parse_result.actions
        else:
            actions_to_run = parse_commands(command_str)

        # 3. Execute validated actions on working_state
        turn_response = self.rule_engine.execute_turn(
            state=working_state, actions=actions_to_run, session_id=session_id
        )

        # 4. Generate verified narration; any LLMError/Exception aborts before commit
        if self.narrator is not None:
            turn_response.narration = self.narrator.narrate(
                executed_results=turn_response.actions_executed,
                state=working_state,
                fallback_narration=turn_response.narration,
            )

        return turn_response, True, actions_to_run
