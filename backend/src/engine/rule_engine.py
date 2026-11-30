"""Deterministic rule engine executing actions and enforcing game invariants."""

from typing import List, Dict, Callable
from src.models.world import World
from src.models.state import GameState
from src.models.actions import Action, ActionResult, TurnResponse
from src.engine.invariants import check_invariants
from src.engine.actions import (
    execute_move,
    execute_take,
    execute_drop,
    execute_use,
    execute_talk,
    execute_trade,
    execute_look,
    execute_inventory,
)


class DeterministicRuleEngine:
    """Orchestrates action dispatch, invariant validation, and turn execution."""

    def __init__(self, world: World):
        self.world = world
        self.handlers: Dict[str, Callable[[GameState, World, Action], ActionResult]] = {
            "move": execute_move,
            "take": execute_take,
            "drop": execute_drop,
            "use": execute_use,
            "talk": execute_talk,
            "trade": execute_trade,
            "look": execute_look,
            "inventory": execute_inventory,
        }

    def execute_action(self, state: GameState, action: Action) -> ActionResult:
        handler = self.handlers.get(action.action.lower().strip())
        if not handler:
            return ActionResult(
                action=action.action,
                success=False,
                narration=f"Unknown action: '{action.action}'. Supported actions: move, take, drop, use, talk, trade, look, inventory.",
                reason_code="INVALID_ACTION",
            )

        result = handler(state, self.world, action)

        # Invariant check: run after state mutation (success or hazard state change)
        if result.success or result.reason_code in ("ITEM_NOT_PORTABLE_HAZARD", "USE_FAILED_HAZARD"):
            check_invariants(state, self.world)

        return result

    def execute_turn(
        self, state: GameState, actions: List[Action], session_id: str = ""
    ) -> TurnResponse:
        executed_results: List[ActionResult] = []
        overall_success = True
        error_msg = None
        error_code = None
        narrations = []

        for action in actions:
            result = self.execute_action(state, action)
            executed_results.append(result)
            narrations.append(result.narration)

            if not result.success:
                overall_success = False
                error_msg = result.narration
                error_code = result.reason_code
                # Stop turn execution immediately at the first invalid action
                break

        return TurnResponse(
            session_id=session_id,
            success=overall_success,
            actions_executed=executed_results,
            error=error_msg,
            reason_code=error_code,
            state=state,
            narration="\n\n".join(narrations) if narrations else "Nothing happens.",
            game_over=state.world_flags.get("game_over", False),
            game_won=state.world_flags.get("game_won", False),
        )
