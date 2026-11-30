# Architecture & Design Decisions — The Last Beacon

## 1. Deterministic Rule Engine + Untrusted LLM Separation
- **Decision:** All world state transitions, inventory capacity (`5`), coin balances, health (`0..10`), door locks, and win/loss conditions live exclusively in `backend/src/engine/rule_engine.py` and `world/world.yaml`.
- **Rationale:** The LLM (`qwen3:4b`) is treated as untrusted natural-language translation/narration only. Prompt-injection attempts cannot mutate game state because the parser only emits typed actions and the rule engine validates every precondition deterministically.

## 2. Copy-Before-Execution Turn Orchestration (`TurnOrchestrator`)
- **Decision:** `TurnOrchestrator.process_turn` deep-copies `original_state` into `working_state` before parsing or executing actions. On parser errors, clarification requests, or LLM 503 timeouts/unavailability, `should_commit=False` is returned and neither SQLite nor in-memory session state is mutated.
- **Rationale:** Prevents partial or corrupted state mutations when LLM parsing or narration fails mid-turn.

## 3. Native Ollama `/api/chat` with `think: false` + Structured JSON Schema
- **Decision:** `OllamaClient` targets Ollama's native `/api/chat` endpoint with `"think": false`, `"stream": false`, `"options": {"temperature": 0.0, "num_predict": ...}`, and `"format": ParserOutputSchema.model_json_schema()`, with `LLM_TIMEOUT=30.0`.
- **Rationale:** Qwen3:4b emits `<think>...</think>` reasoning tokens by default, which previously exhausted 256-token budgets before producing JSON. Disabling thinking via native `/api/chat` (`think: false`) and constraining output via `format` eliminated reasoning-truncation failures while keeping deterministic latency (~11–15s/turn locally).

## 4. Per-Action Discriminated Union Schema (`StrictActionSchema`)
- **Decision:** Replaced the single flat `StrictActionSchema` (where all optional fields had `= None`) with a Pydantic discriminated union (`Annotated[Union[MoveActionSchema, TakeActionSchema, DropActionSchema, UseActionSchema, TalkActionSchema, TradeActionSchema, LookActionSchema, InventoryActionSchema], Field(discriminator="action")]`) where every variant sets `ConfigDict(extra="forbid")` and non-empty field validators.
- **Rationale:** In the flat schema, JSON Schema only marked `"action"` as `required`, allowing `qwen3:4b` to omit `item_id` or split a single `trade` command into two incomplete action objects. Per-action variants enforce exact `required` fields in Ollama's grammar and reject malformed lists before any action executes.

## 5. Schema-Aware JSON Extraction & Narration Grounding Filter
- **Decision:** `extract_schema_json` scans fenced blocks and balanced JSON objects, selecting the last valid `ParserOutputSchema`-conforming object. `NarrationGenerator` skips LLM calls on failed actions and applies a reasoning-leakage regex + 100-word non-terminal cap with deterministic fallback.
- **Rationale:** Prevents leaked chain-of-thought prose or fabricated success descriptions from reaching the player.

## 6. SQLite Persistence & Single-Server SPA Serving
- **Decision:** Sessions and atomic turn logs are persisted in SQLite (`game_master.db` by default) via SQLAlchemy. FastAPI serves `/api/*` and mounts the production React + Vite build (`frontend/dist/`) when present.
- **Rationale:** Survives backend restarts cleanly while allowing both dev (Vite proxy) and single-server production modes.
