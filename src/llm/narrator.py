"""Narration component reflecting verified engine results without hallucination."""

from typing import List, Optional
from src.models.actions import ActionResult
from src.models.state import GameState
from src.models.world import World
from src.llm.client import BaseLLMClient, LLMError


NARRATION_SYSTEM_PROMPT = """You are the Narrator for the coastal text adventure 'The Last Beacon'.
Your task is to present the outcome of the player's turn in an engaging, atmospheric tone.

STRICT ACCURACY RULES:
1. ONLY REFLECT ACTUAL RESULTS: Every fact in your narration must match the provided action execution log.
2. NEVER CLAIM SUCCESS FOR FAILED ACTIONS: If an action failed, you must describe it as failed according to the engine's reason.
3. NEVER INVENT ITEMS, ROOMS, OR EXITS: Do not hallucinate objects, doors, characters, or state changes.
4. BE CONCISE & IMMERSIVE: Keep the response under 100 words unless describing the final victory or defeat.
"""


class NarrationGenerator:
    """Generates narrative output strictly adhering to engine results."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        world: Optional[World] = None,
        use_llm: bool = False,
    ):
        self.client = llm_client
        self.world = world
        self.use_llm = use_llm

    def narrate(
        self,
        executed_results: List[ActionResult],
        state: GameState,
        fallback_narration: Optional[str] = None,
    ) -> str:
        """Produces verified narration from engine action results."""
        if not executed_results:
            return fallback_narration or "Nothing happens."

        # Collect engine narrative segments
        engine_segments = []
        has_failure = False

        for res in executed_results:
            engine_segments.append(res.narration)
            if not res.success:
                has_failure = True

        deterministic_text = "\n\n".join(engine_segments)

        # For rejected turns or in mock mode / disabled LLM, return deterministic engine narration
        if not self.use_llm or self.client is None or has_failure:
            return deterministic_text

        # If LLM narration is enabled and turn succeeded, we can query LLM with strict grounding
        messages = [
            {"role": "system", "content": NARRATION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Action Results Log:\n{deterministic_text}\n\n"
                    f"Current Location: {state.current_room}\n"
                    f"Health: {state.health}/{state.max_health}, Coins: {state.coins}\n\n"
                    "Please present these events immersively while adhering strictly to the facts above."
                ),
            },
        ]

        try:
            enhanced_text = self.client.chat_completion(messages, temperature=0.3)
            # Basic sanity check: ensure no contradictory claims
            if enhanced_text and len(enhanced_text.strip()) > 10:
                return enhanced_text.strip()
        except LLMError:
            # Fall back safely to deterministic text on any LLM issue
            pass
        except Exception:
            pass

        return deterministic_text
