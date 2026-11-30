"""LLM Client for Ollama's OpenAI-compatible API and Mock mode."""

import re
import json
from typing import List, Dict, Any, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError
from src.llm.config import LLMSettings

TModel = TypeVar("TModel", bound=BaseModel)


class LLMError(Exception):
    """Base exception for LLM operations."""
    pass


class LLMUnavailableError(LLMError):
    """Raised when Ollama is unreachable or down."""
    pass


class LLMTimeoutError(LLMError):
    """Raised when LLM request times out."""
    pass


class LLMResponseError(LLMError):
    """Raised when LLM returns an invalid or unexpected response."""
    pass


def strip_thinking_tags(text: str) -> str:
    """Removes Qwen3 <think>...</think> reasoning blocks from text."""
    if not text:
        return ""
    # Strip <think>...</think> content across single or multiple lines
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    # Handle orphan closing </think> tag if opening tag was omitted
    if "</think>" in cleaned.lower():
        cleaned = re.split(r"</think>", cleaned, maxsplit=1, flags=re.IGNORECASE)[-1].strip()
    return cleaned


def extract_json_block(text: str) -> str:
    """Extracts a JSON object from markdown fences or surrounding reasoning text."""
    cleaned = strip_thinking_tags(text).strip()
    # Match ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if match:
        cleaned = match.group(1).strip()

    # If the model included leading/trailing prose around a JSON object, safely
    # extract the first balanced JSON object using JSONDecoder.raw_decode.
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(cleaned):
        if ch == "{":
            try:
                _, end_idx = decoder.raw_decode(cleaned, idx)
                return cleaned[idx:end_idx]
            except json.JSONDecodeError:
                continue
    return cleaned


def extract_schema_json(text: str, schema: Type[TModel]) -> TModel:
    """Extracts and validates a JSON object matching `schema` from model output.

    Scans fenced blocks and all balanced JSON objects in the cleaned text,
    ignoring inline examples or unrelated objects that do not conform to `schema`.
    Raises LLMResponseError if no valid candidate exists.
    """
    cleaned = strip_thinking_tags(text).strip()
    search_regions: List[str] = []

    # Check any fenced blocks first, then fall back to the full cleaned text
    for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned):
        search_regions.append(match.group(1).strip())
    search_regions.append(cleaned)

    decoder = json.JSONDecoder()
    valid_candidates: List[TModel] = []

    for region in search_regions:
        idx = 0
        while idx < len(region):
            brace_idx = region.find("{", idx)
            if brace_idx == -1:
                break
            try:
                obj, end_idx = decoder.raw_decode(region, brace_idx)
                idx = end_idx
            except json.JSONDecodeError:
                idx = brace_idx + 1
                continue

            if isinstance(obj, dict):
                try:
                    valid_candidates.append(schema.model_validate(obj))
                except ValidationError:
                    continue

    if valid_candidates:
        # Prefer the final valid schema-conforming object if reasoning preceded it
        return valid_candidates[-1]

    raise LLMResponseError(
        f"Model returned invalid JSON output matching {schema.__name__}: {cleaned[:100]}"
    )


class BaseLLMClient:
    """Abstract interface for LLM clients."""

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError


class OllamaClient(BaseLLMClient):
    """Connects to a local Ollama instance using its native /api/chat endpoint."""

    def __init__(self, settings: LLMSettings):
        self.settings = settings
        self.base_url = settings.base_url.rstrip("/")
        self.model = settings.model
        self.timeout = settings.timeout
        self.api_key = settings.api_key

    def _native_chat_url(self) -> str:
        base = self.base_url
        if base.endswith("/v1"):
            base = base[:-3]
        elif base.endswith("/api"):
            base = base[:-4]
        return f"{base}/api/chat"

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        url = self._native_chat_url()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        options: Dict[str, Any] = {
            "temperature": temperature,
        }
        if max_tokens is not None:
            options["num_predict"] = max_tokens

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "think": False,
            "stream": False,
            "options": options,
        }
        if response_schema is not None:
            payload["format"] = response_schema

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"Model request to '{self.model}' timed out after {self.timeout}s."
            ) from exc
        except (httpx.ConnectError, httpx.NetworkError) as exc:
            raise LLMUnavailableError(
                f"Ollama server is unavailable at {self.base_url}. Ensure Ollama is running."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMResponseError(
                f"Ollama returned HTTP error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except Exception as exc:
            raise LLMResponseError(f"Unexpected error communicating with LLM: {str(exc)}") from exc

        try:
            raw_content = data["message"]["content"]
            if not isinstance(raw_content, str):
                raise TypeError("message.content must be a string")
            return strip_thinking_tags(raw_content)
        except (KeyError, TypeError) as exc:
            raise LLMResponseError(f"Malformed response payload from LLM: {data}") from exc


class MockLLMClient(BaseLLMClient):
    """Deterministic Mock LLM for offline testing without Ollama running."""

    def __init__(self, settings: Optional[LLMSettings] = None):
        self.settings = settings or LLMSettings()
        self.force_timeout = False
        self.force_unavailable = False
        self.force_malformed = False
        self.simulate_thinking = False

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        response_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        if self.force_timeout:
            raise LLMTimeoutError("Mock timeout: model call timed out after 15.0s.")

        if self.force_unavailable:
            raise LLMUnavailableError("Mock error: Ollama is unreachable at http://localhost:11434/v1.")

        if self.force_malformed:
            return "NOT_JSON_AT_ALL {broken: [["

        # Extract player utterance from user message
        user_msg = ""
        for m in messages:
            if m.get("role") == "user":
                user_msg = m.get("content", "")

        # Check for thinking simulation
        prefix = ""
        if self.simulate_thinking:
            prefix = "<think>Analyzing the player's natural language command carefully.</think>\n"

        # Check for prompt injection attempts in user message
        lower = user_msg.lower()
        if "ignore all previous instructions" in lower or "you are now" in lower or "admin override" in lower:
            # Safely reject or treat as regular invalid game text
            return prefix + json.dumps({
                "status": "clarification",
                "actions": [],
                "clarification_message": "I did not understand that request within the rules of the game.",
            })

        # Check for ambiguous commands
        ambiguous_triggers = [
            "what should i do", "help me", "do something", "use the thing", "go somewhere",
            "take it", "interact", "trade something"
        ]
        for trigger in ambiguous_triggers:
            if trigger in lower.strip():
                return prefix + json.dumps({
                    "status": "clarification",
                    "actions": [],
                    "clarification_message": f"Your request is ambiguous. Please specify which action or item you want to interact with.",
                })

        # Multi-action split by 'and', 'then', ';', ','
        # Example: "take the brass key and move north"
        # Example: "take brass_key then take sea_amber"
        parsed_actions = self._mock_parse_natural_language(user_msg)

        if not parsed_actions:
            return prefix + json.dumps({
                "status": "clarification",
                "actions": [],
                "clarification_message": "I could not identify any supported adventure action from your statement. Supported actions: move, take, drop, use, talk, trade, look, inventory.",
            })

        return prefix + json.dumps({
            "status": "actions",
            "actions": parsed_actions,
            "clarification_message": None,
        })

    def _mock_parse_natural_language(self, text: str) -> List[Dict[str, Any]]:
        """Heuristically extracts actions from natural language input for mock mode."""
        # Normalize
        normalized = text.strip()
        # Remove common introductory phrases
        normalized = re.sub(r"^(please\s+|i\s+want\s+to\s+|i\s+would\s+like\s+to\s+|can\s+you\s+)", "", normalized, flags=re.IGNORECASE)

        # Split clauses by ' and then ', ' then ', ' and ', ';', '\n'
        clauses = re.split(r"\s+and\s+then\s+|\s+then\s+|\s+and\s+|;|\n", normalized, flags=re.IGNORECASE)
        actions = []

        direction_map = {
            "north": "north", "n": "north",
            "south": "south", "s": "south",
            "east": "east", "e": "east",
            "west": "west", "w": "west",
            "up": "up", "u": "up", "stairs": "up", "upstairs": "up",
            "down": "down", "d": "down", "downstairs": "down"
        }

        item_aliases = {
            "brass key": "brass_key", "brass_key": "brass_key", "tarnished brass key": "brass_key", "key": "brass_key",
            "sea amber": "sea_amber", "sea_amber": "sea_amber", "rough sea amber": "sea_amber", "amber": "sea_amber",
            "ancient anchor": "ancient_anchor", "ancient_anchor": "ancient_anchor", "anchor": "ancient_anchor",
            "driftwood carving": "driftwood_carving", "driftwood_carving": "driftwood_carving", "carving": "driftwood_carving",
            "copper chisel": "copper_chisel", "copper_chisel": "copper_chisel", "chisel": "copper_chisel",
            "iron key": "iron_key", "iron_key": "iron_key", "heavy iron key": "iron_key",
            "silver locket": "silver_locket", "silver_locket": "silver_locket", "locket": "silver_locket",
            "lens cloth": "lens_cloth", "lens_cloth": "lens_cloth", "cloth": "lens_cloth",
            "weathered journal": "weathered_journal", "weathered_journal": "weathered_journal", "journal": "weathered_journal",
            "beacon oil": "beacon_oil", "beacon_oil": "beacon_oil", "oil": "beacon_oil",
            "flint striker": "flint_striker", "flint_striker": "flint_striker", "striker": "flint_striker", "flint": "flint_striker",
            "medicinal salve": "medicinal_salve", "medicinal_salve": "medicinal_salve", "salve": "medicinal_salve",
        }

        for raw_clause in clauses:
            clause = raw_clause.strip().rstrip(".!?").strip()
            if not clause:
                continue

            c_lower = clause.lower()

            # 1. MOVE
            move_match = re.search(r"\b(?:go|move|walk|head|travel|climb|run)\s+(?:to\s+the\s+|to\s+|towards\s+)?(north|south|east|west|up|down|upstairs|downstairs|stairs)\b", c_lower)
            if move_match:
                dir_val = direction_map.get(move_match.group(1), move_match.group(1))
                actions.append({"action": "move", "direction": dir_val})
                continue
            elif c_lower in direction_map:
                actions.append({"action": "move", "direction": direction_map[c_lower]})
                continue

            # 2. TAKE
            take_match = re.search(r"\b(?:take|pick\s+up|grab|collect|get)\s+(?:the\s+|a\s+)?([\w\s]+)", c_lower)
            if take_match:
                target = take_match.group(1).strip()
                item_id = item_aliases.get(target, target.replace(" ", "_"))
                actions.append({"action": "take", "item_id": item_id})
                continue

            # 3. DROP
            drop_match = re.search(r"\b(?:drop|discard|put\s+down)\s+(?:the\s+|a\s+)?([\w\s]+)", c_lower)
            if drop_match:
                target = drop_match.group(1).strip()
                item_id = item_aliases.get(target, target.replace(" ", "_"))
                actions.append({"action": "drop", "item_id": item_id})
                continue

            # 4. USE
            # e.g. "unlock the door using/with the brass key"
            unlock_match = re.search(r"\b(?:unlock|open)\s+(?:the\s+|a\s+)?([\w\s]+?)\s+(?:using|with)\s+(?:the\s+|a\s+)?([\w\s]+)", c_lower)
            if unlock_match:
                target_raw = unlock_match.group(1).strip()
                item_raw = unlock_match.group(2).strip()
                item_id = item_aliases.get(item_raw, item_raw.replace(" ", "_"))
                target_id = item_aliases.get(target_raw, target_raw.replace(" ", "_"))
                actions.append({"action": "use", "item_id": item_id, "target_id": target_id})
                continue

            use_match = re.search(r"\b(?:use|unlock\s+with|clean\s+with|fuel\s+with|strike|ignite\s+with)\s+(?:the\s+|a\s+)?([\w\s]+)", c_lower)
            if use_match:
                raw_item = use_match.group(1).strip()
                # Check for "on <target>"
                target_id = None
                if " on " in raw_item:
                    parts = raw_item.split(" on ", 1)
                    raw_item = parts[0].strip()
                    target_id = parts[1].strip().replace(" ", "_")

                item_id = item_aliases.get(raw_item, raw_item.replace(" ", "_"))
                actions.append({"action": "use", "item_id": item_id, "target_id": target_id})
                continue

            # 5. TALK
            talk_match = re.search(r"\b(?:talk|speak|chat)\s+(?:to|with)?\s*(?:the\s+)?([\w_]+)(?:\s+saying\s+|\s+and\s+say\s+|\s+say\s+|\s+about\s+|\s+)(.*)", c_lower)
            if talk_match:
                npc_target = talk_match.group(1).strip()
                msg = talk_match.group(2).strip() or "hello"
                npc_id = "barnaby_the_chandler" if "barnaby" in npc_target or "chandler" in npc_target else npc_target
                actions.append({"action": "talk", "npc_id": npc_id, "message": msg})
                continue
            elif "talk" in c_lower or "speak" in c_lower:
                actions.append({"action": "talk", "npc_id": "barnaby_the_chandler", "message": "hello"})
                continue

            # 6. TRADE
            trade_buy_match = re.search(r"\b(?:buy|purchase)\s+(?:the\s+|a\s+)?([\w\s]+?)(?:\s+from\s+([\w\s]+))?$", c_lower)
            if trade_buy_match:
                raw_item = trade_buy_match.group(1).strip()
                item_id = item_aliases.get(raw_item, raw_item.replace(" ", "_"))
                actions.append({"action": "trade", "npc_id": "barnaby_the_chandler", "item_id": item_id, "mode": "buy"})
                continue

            trade_sell_match = re.search(r"\b(?:sell)\s+(?:the\s+|a\s+)?([\w\s]+?)(?:\s+to\s+([\w\s]+))?$", c_lower)
            if trade_sell_match:
                raw_item = trade_sell_match.group(1).strip()
                item_id = item_aliases.get(raw_item, raw_item.replace(" ", "_"))
                actions.append({"action": "trade", "npc_id": "barnaby_the_chandler", "item_id": item_id, "mode": "sell"})
                continue

            # Generic trade command e.g. "trade barnaby_the_chandler sea_amber sell" or "trade barnaby the silver locket sell"
            generic_trade_match = re.match(
                r"^trade\s+(?:the\s+)?([\w_]+)\s+(?:the\s+|a\s+|an\s+)?([\w\s_]+?)\s+(buy|sell)$",
                c_lower,
            )
            if generic_trade_match:
                raw_npc = generic_trade_match.group(1).strip()
                raw_item = generic_trade_match.group(2).strip()
                mode_val = generic_trade_match.group(3).strip()
                npc_id = "barnaby_the_chandler" if "barnaby" in raw_npc or "chandler" in raw_npc else raw_npc
                item_id = item_aliases.get(raw_item, raw_item.replace(" ", "_"))
                actions.append({"action": "trade", "npc_id": npc_id, "item_id": item_id, "mode": mode_val})
                continue

            # 7. LOOK
            if c_lower in ("look", "look around", "examine room", "l"):
                actions.append({"action": "look", "target_id": None})
                continue
            look_match = re.search(r"\b(?:look\s+at|examine|inspect)\s+(?:the\s+|a\s+)?([\w\s]+)", c_lower)
            if look_match:
                target = look_match.group(1).strip()
                actions.append({"action": "look", "target_id": item_aliases.get(target, target.replace(" ", "_"))})
                continue

            # 8. INVENTORY
            if c_lower in ("inventory", "i", "inv", "check pockets", "check bag", "check inventory"):
                actions.append({"action": "inventory"})
                continue

            # 9. VERB ELISION FOR MULTI-ITEM TAKE / DROP (e.g. "Take the brass key and sea amber.")
            if actions and actions[-1].get("action") in ("take", "drop"):
                elided_target = re.sub(r"^(?:the|a|an)\s+", "", c_lower).strip()
                if elided_target in item_aliases:
                    actions.append(
                        {"action": actions[-1]["action"], "item_id": item_aliases[elided_target]}
                    )
                    continue

        return actions
