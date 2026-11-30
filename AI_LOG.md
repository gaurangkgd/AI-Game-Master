# AI & Engineering Log — The Last Beacon

## Time Spent & Tools Used
- **Total Time Spent:** ~9.5 hours (world & rules design, deterministic engine, FastAPI + SQLite persistence, Ollama `qwen3:4b` parser/narrator, eval runner, React/Vite UI, and live `qwen3:4b` debugging).
- **AI Tools Used:**
  - **AI Coding Assistants (Claude / Gemini in IDE):** Used to scaffold FastAPI routes, SQLAlchemy models, React + Tailwind components, Pytest/Vitest suites, and debug live `qwen3:4b` JSON schema issues; every change was verified against unit tests and live local Ollama runs.
  - **Local Runtime Model (`qwen3:4b` via Ollama):** Used at runtime for natural-language action parsing and narration.

## Note on World Authoring
No starter kit was provided with the brief, so the entire world (`world/world.yaml`), game rules (`RULES.md`), sample evaluation sessions (`eval/sample_sessions.jsonl`), and winning walkthrough (`eval/walkthrough.txt`) were authored from scratch.

## Example Prompts Used (Development & Runtime)
1. **Runtime Action Parser System Prompt (`backend/src/llm/parser.py`):** Instructs `qwen3:4b` to emit pure JSON matching `ParserOutputSchema` with per-action required fields, multi-item verb elision, clarification on ambiguity, and prompt-injection rejection (`/no_think`).
2. **Runtime Narrator Grounding Prompt (`backend/src/llm/narrator.py`):** Passes only deterministic `ActionResult` outcomes and room context so the model narrates what actually succeeded without inventing state changes.
3. **Engineering Prompt (Live Qwen3 Multi-Action & Trade Debugging):** *"Inspect the raw Qwen3 parser response, token limit, and prompt for 'Take the brass key and sea amber.' and 'Trade Barnaby the silver locket sell.' Fix malformed/partial action JSON without weakening schema validation or allowing partial state mutation."*
4. **Engineering Prompt (Frontend Storm Atmosphere):** *"Upgrade the existing LighthouseScene layers with 3-depth diagonal rain, moving ocean waves with shoreline foam and splashes, and randomized branching lightning while preserving all gameplay functionality and prefers-reduced-motion."*

## Live Ollama `qwen3:4b` Issues Encountered & Fixes

### Issue 1: Timeout & Empty/Truncated JSON from Qwen3 Thinking Tokens
- **Symptom:** Live turns timed out at `15.0s` or failed with `Model returned invalid JSON output matching ParserOutputSchema: We are given...` because Qwen3 spent its token budget on `<think>` / reasoning text.
- **How We Caught It & Fix:** Inspected raw Ollama responses; switched `OllamaClient` to native `/api/chat` with `"think": false`, raised default `LLM_TIMEOUT` to `30.0s`, set parser `num_predict=512` with `format: ParserOutputSchema.model_json_schema()`, and added `extract_schema_json` + narration reasoning-leakage fallback.

### Issue 2: Multi-Item Command Partial Execution (`"Take the brass key and sea amber."`)
- **Symptom:** `qwen3:4b` emitted a valid first `take` action (`brass_key`) and a malformed second action (`{"action": "take", ": ": "item_id"}`) under the unconstrained `List[Dict[str, Any]]` schema, causing `brass_key` to be taken while the second action failed.
- **How We Caught It & Fix:** Tested live `qwen3:4b` in the UI and inspected raw output; added strict schema validation before execution so any malformed action rejects the entire list with zero partial mutation; updated `SYSTEM_PROMPT` and `MockLLMClient` verb-elision handling.

### Issue 3: Live Trade-Command Partial/Split JSON (`"Trade Barnaby the silver locket sell."` & `"Sell the silver locket to Barnaby."`)
- **Symptom:** UI displayed `Model returned invalid JSON output matching ParserOutputSchema: { "status": "actions", "actions": [ { "action": "trade", "npc_id": "barnaby_the_`.
- **How We Caught It & Fix:** Raw `/api/chat` inspection showed `done_reason: stop` at `50` and `70` tokens (the `100`-char slice in `LLMResponseError` truncated the preview). Because the flat `StrictActionSchema` marked optional fields `= None`, Ollama's JSON Schema only required `"action"`, allowing `qwen3:4b` to omit `item_id` or split one `trade` into two partial objects. Replaced it with a per-action discriminated union (`MoveActionSchema`, `TakeActionSchema`, `DropActionSchema`, `UseActionSchema`, `TalkActionSchema`, `TradeActionSchema`, `LookActionSchema`, `InventoryActionSchema`) with `extra="forbid"` and non-empty validators, updated `SYSTEM_PROMPT` rule #2, and updated `MockLLMClient`.

## Remaining Limitations
- `eval/eval_runner.py` (`make eval` / `python make.py eval`) runs in **mock mode only** (`MOCK_LLM=1`); live `qwen3:4b` behavior was verified via targeted live probes and a manual 25-turn frontend playthrough.
- Live `qwen3:4b` turn latency on local hardware averages ~12.9s (`p50 = 13,747 ms`, `p90 = 14,409 ms` nearest-rank in the completed 25-turn session).
- Small 4B models can still occasionally return `clarification` or fail a rule precondition on verbose phrasings (observed on 2 of 25 turns in the live playthrough before rephrasing).
- Demo video is not included in the repository yet.
