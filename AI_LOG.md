# AI & Engineering Log — The Last Beacon

## Development Milestones
1. **World & Deterministic Engine:** Authored `world/world.yaml` (6 rooms, 2 locked doors, 12 items, NPC Barnaby the Chandler, beacon restoration puzzle) and deterministic rule engine with state invariants (`RULES.md`).
2. **FastAPI + SQLite + React/Vite UI:** Built `/api/health`, `/api/new`, `/api/turn`, SQLite `sessions`/`turn_logs` persistence, and React + Tailwind interface with save/load session support and debug panel.
3. **Mock Evaluation & Hardening (`eval/eval_runner.py`):** Implemented offline mock evaluation covering parser accuracy, rule engine correctness, 25-step walkthroughs, 60-turn long session, and hardening/security checks.

## Live Ollama `qwen3:4b` Issues Encountered & Fixes

### Issue 1: Timeout & Empty/Truncated JSON from Qwen3 Thinking Tokens
- **Symptom:** Live turns timed out at `15.0s` or failed with `Model returned invalid JSON output matching ParserOutputSchema: We are given...` because Qwen3 spent its token budget on `<think>` / reasoning text.
- **Fix:** Switched `OllamaClient` to native `/api/chat` with `"think": false`, raised default `LLM_TIMEOUT` to `30.0s`, set parser `num_predict=512` with `format: ParserOutputSchema.model_json_schema()`, and added `extract_schema_json` + narration reasoning-leakage fallback.

### Issue 2: Multi-Item Command Partial Execution (`"Take the brass key and sea amber."`)
- **Symptom:** `qwen3:4b` emitted a valid first `take` action (`brass_key`) and a malformed second action (`{"action": "take", ": ": "item_id"}`) under the unconstrained `List[Dict[str, Any]]` schema, causing `brass_key` to be taken while the second action failed.
- **Fix:** Added `StrictActionSchema` validation before execution so any malformed action rejects the entire list with zero partial mutation; updated `SYSTEM_PROMPT` and `MockLLMClient` verb-elision handling; verified live `qwen3:4b` returns `[('take', 'brass_key'), ('take', 'sea_amber')]`.

### Issue 3: Live Trade-Command Partial/Split JSON (`"Trade Barnaby the silver locket sell."` & `"Sell the silver locket to Barnaby."`)
- **Symptom:** UI displayed `Model returned invalid JSON output matching ParserOutputSchema: { "status": "actions", "actions": [ { "action": "trade", "npc_id": "barnaby_the_`.
- **Root Cause:** Raw `/api/chat` inspection showed `done_reason: stop` at `50` and `70` tokens (not token exhaustion; the `100`-char slice in `LLMResponseError` truncated the preview). Because the flat `StrictActionSchema` marked optional fields `= None`, Ollama's JSON Schema only required `"action"`. As a result, `qwen3:4b` omitted `item_id` on `"Trade Barnaby the silver locket sell."` and split `"Sell the silver locket to Barnaby."` into two partial `trade` objects. `MockLLMClient` also failed multi-word `trade <npc> <the item> <mode>` phrasing.
- **Fix:** Replaced the flat schema with a per-action discriminated union (`MoveActionSchema`, `TakeActionSchema`, `DropActionSchema`, `UseActionSchema`, `TalkActionSchema`, `TradeActionSchema`, `LookActionSchema`, `InventoryActionSchema`) with `extra="forbid"` and non-empty validators, updated `SYSTEM_PROMPT` rule #2, and updated `MockLLMClient`'s generic trade regex. Verified both commands against live `qwen3:4b` (`[('trade', 'barnaby_the_chandler', 'silver_locket', 'sell')]`) and added regression tests.

## Remaining Limitations
- `eval/eval_runner.py` (`python make.py eval`) runs in **mock mode only** (`MOCK_LLM=1`); live `qwen3:4b` behavior was verified via targeted live probes and a manual 25-turn frontend playthrough rather than an automated 60-turn live eval run.
- Live `qwen3:4b` turn latency on local hardware averages ~12.9s (`p50 = 13,747 ms`, `p90 = 14,409 ms` nearest-rank in the completed 25-turn session).
- Small 4B models can still occasionally return `clarification` or fail a rule precondition on ambiguous/verbose phrasings (observed on 2 of 25 turns in the live playthrough before rephrasing).
- Demo video is not included in this repository.
