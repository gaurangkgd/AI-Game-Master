"""Narration component reflecting verified engine results without hallucination."""

import re
from typing import List, Optional
from src.models.actions import ActionResult
from src.models.state import GameState
from src.models.world import World
from src.llm.client import BaseLLMClient, LLMError, strip_thinking_tags


NARRATION_SYSTEM_PROMPT = """You are the Narrator for the coastal text adventure 'The Last Beacon'.
Your task is to present the outcome of the player's turn in simple, natural, easy-to-read second-person ('You ...') story prose using everyday English.

STRICT ACCURACY RULES:
1. ONLY REFLECT ACTUAL RESULTS: Every fact in your narration must match the provided action execution log and current game state.
2. NEVER CLAIM SUCCESS FOR FAILED ACTIONS: If an action failed, you must describe it as failed according to the engine's reason.
3. NEVER INVENT ITEMS, ROOMS, OR EXITS: Do not hallucinate objects, doors, characters, or state changes.
4. SIMPLE, CLEAR & CONCISE: Use short, clear sentences and common everyday words. Keep the response under 100 words unless describing the final victory or defeat.
5. PLAYER-FACING PROSE ONLY: Output ONLY the final story narration. Never include reasoning, analysis, planning, bullet points, rule references, or meta-commentary.
/no_think
"""

# Patterns indicating leaked LLM reasoning, planning, or prompt-instruction echo
_REASONING_LEAK_PATTERNS = (
    r"\bwe are given\b",
    r"\bfirst,\s+the user\b",
    r"\bthe user has given\b",
    r"\baction results log\b",
    r"\bstrict accuracy rules\b",
    r"\bexample structure\s*:",
    r"\bapproach\s*:",
    r"\bsteps\s*:",
    r"\bthe key facts are\b",
    r"\bthe log says\b",
    r"\bi['’]?m the narrator\b",
    r"\bwe must\b",
    r"\bwe need to\b",
    r"\bi need to\b",
    r"\blet['’]?s\b",
    r"\bimportant\s*:",
    r"\bhowever,\s+the rules\b",
    r"\bcurrent location\s*:",
)
_REASONING_LEAK_RE = re.compile("|".join(_REASONING_LEAK_PATTERNS), flags=re.IGNORECASE)
_LIST_LINE_RE = re.compile(r"^\s*(?:\d+\.|[-*])\s+", flags=re.MULTILINE)


def _has_reasoning_leakage(text: str) -> bool:
    """Returns True if text contains leaked model reasoning, planning, or instructions."""
    if _REASONING_LEAK_RE.search(text):
        return True
    if _LIST_LINE_RE.search(text):
        return True
    return False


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

        enhanced_text = self.client.chat_completion(
            messages, temperature=0.3, max_tokens=200
        )
        cleaned = strip_thinking_tags(enhanced_text).strip()
        is_terminal = bool(
            state.world_flags.get("game_won") or state.world_flags.get("game_over")
        )

        # Reject leaked reasoning/planning, empty output, or over-length non-terminal narration
        if (
            cleaned
            and len(cleaned) > 10
            and not _has_reasoning_leakage(cleaned)
            and (is_terminal or len(cleaned.split()) <= 100)
        ):
            return cleaned

        return deterministic_text
