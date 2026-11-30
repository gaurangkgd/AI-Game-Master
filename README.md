 # The Last Beacon — AI Game Master

An atmospheric coastal lighthouse text adventure powered by a **deterministic Python/FastAPI rule engine**, **SQLite persistence**, a **local Ollama (`qwen3:4b`) natural-language parser & narrator**, and a **React + Vite + Tailwind CSS** stormy coastal interface.

> **Demo Video (≤ 3 min):** [YouTube](https://www.youtube.com/watch?v=LxweBXGk828) | [Google Drive](https://drive.google.com/file/d/1mmEi7ZLlGWOJ4OtcyaU5HHoFvuO-Gdj1/view)

---

## Problem Statement

Production AI agents face a core reliability challenge: small local language models (such as 4B-parameter models) are great at understanding messy natural language and writing engaging prose, but they are **untrusted and unpredictable**—they can omit required JSON fields, split single intents across multiple objects, leak `<think>` reasoning, hallucinate items or outcomes, or be tricked by prompt injection.

**The goal:** Let players type any plain-English command (including multi-action sentences and trading) while guaranteeing in code that **zero game rules are ever broken**, **state is never half-mutated on failure**, and **narration never contradicts what actually happened**.

*(Note: No starter kit was provided for this project, so the world [`world/world.yaml`](world/world.yaml), [`RULES.md`](RULES.md), evaluation sessions [`eval/sample_sessions.jsonl`](eval/sample_sessions.jsonl), and [`eval/walkthrough.txt`](eval/walkthrough.txt) were authored from scratch.)*

---

## Our Solution

1. **Strict Separation of AI vs. Deterministic Rules:**
   - The LLM (`qwen3:4b`) **never** modifies game state directly.
   - [`ActionParser`](backend/src/llm/parser.py) translates natural language into a **per-action discriminated union schema** (`MoveActionSchema`, `TakeActionSchema`, `DropActionSchema`, `UseActionSchema`, `TalkActionSchema`, `TradeActionSchema`, `LookActionSchema`, `InventoryActionSchema`) with `ConfigDict(extra="forbid")` and non-empty field validators. If *any* action in a multi-action list is malformed, the entire list is rejected before execution.
   - [`DeterministicRuleEngine`](backend/src/engine/rule_engine.py) executes actions in order against [`world/world.yaml`](world/world.yaml) and [`RULES.md`](RULES.md), stopping on the first rule failure and enforcing item conservation, 5-item capacity, health (`0..10`), coin bounds, door locks, and win/loss conditions.
2. **Copy-Before-Execution (`TurnOrchestrator`):**
   - [`TurnOrchestrator`](backend/src/engine/orchestrator.py) deep-copies `GameState` before parsing or execution. Any `503` LLM timeout/unavailability, malformed JSON, or clarification request rolls back cleanly with zero partial mutation.
3. **Grounded Narration & Local Qwen3 Hardening:**
   - [`OllamaClient`](backend/src/llm/client.py) calls Ollama's native `/api/chat` with `"think": false`, `format: ParserOutputSchema.model_json_schema()`, and a `30.0s` timeout.
   - [`NarrationGenerator`](backend/src/llm/narrator.py) skips LLM calls on failed actions and applies a reasoning-leakage filter + 100-word cap with deterministic fallback.
4. **Offline Mock Mode (`MOCK_LLM=1`):**
   - Runs the entire backend, UI, tests, and evaluation suite deterministically with no local model running.

---

## Technologies Used

| Layer | Technologies |
| :--- | :--- |
| **Backend API & Engine** | Python, FastAPI, Uvicorn, Pydantic v2, PyYAML |
| **Local AI Runtime** | Ollama (`qwen3:4b`), `httpx` (`/api/chat` with `think: false` & JSON schema format), `MockLLMClient` |
| **Persistence** | SQLite, SQLAlchemy (`sessions` & `turn_logs` tables) |
| **Frontend UI** | React 19, Vite 7, Tailwind CSS v4, Lucide Icons, custom CSS/SVG storm & lighthouse animations |
| **Testing & Evaluation** | Pytest (`123` tests), Vitest + React Testing Library (`6` tests), custom `eval/eval_runner.py`, `make.py` / `Makefile` |

---

## Visual Architecture & UI

### System Architecture
![System Architecture](assets/System%20Architecture.png)

### Player & Turn User Flow
![Player & Turn User Flow](assets/User%20Flow.png)

### Gameplay UI
![The Last Beacon Gameplay UI](assets/GamePlay-UI.png)

---

## Quick Start (5 Commands or Fewer)

```bash
cp .env.example .env
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
python make.py run   # or: make run
```

Open **`http://127.0.0.1:8000`** in your browser.

> **Mock vs. Live Ollama Mode:**
> - `MOCK_LLM=1` is the default in [`.env.example`](.env.example), allowing full offline play and testing without Ollama.
> - To play with live **`qwen3:4b`**, pull the model (`ollama pull qwen3:4b`), ensure Ollama is running, and set `MOCK_LLM=0` in `.env` (`LLM_TIMEOUT=30.0`).

### Python Dependencies ([`requirements.txt`](requirements.txt))
- `fastapi>=0.115.0`, `uvicorn[standard]>=0.30.0`, `pydantic>=2.7.0`, `PyYAML>=6.0.1`, `httpx>=0.27.0`, `SQLAlchemy>=2.0.30`, `pytest>=8.0.0`

### Development Mode (Hot Reload)
- **Backend:** `python -m uvicorn src.api.app:app --app-dir backend --reload --host 127.0.0.1 --port 8000`
- **Frontend:** `cd frontend && npm run dev` (proxies `/api/*` to port `8000`)

---

## Running Tests & Evaluation

```bash
python make.py test   # or: make test (123 backend pytest + 6 frontend Vitest tests)
python make.py eval   # or: make eval (mock evaluation suite -> eval_results.json)
python make.py lint   # or: make lint (backend module import checks)
```

---

## Evaluation Findings & Live Metrics

| Suite / Metric | Result | Notes |
| :--- | :--- | :--- |
| **Backend Unit & API Tests** | **123 / 123 passed** | Rules, invariants, persistence, parser schema, 503 rollback, API contracts |
| **Frontend Tests (Vitest)** | **6 / 6 passed** | Gameplay, Current State panel, Save/Load, Debug panel, 503/win/loss banners |
| **Mock Parser Accuracy (`make eval`)** | **25 / 25 (100.0%)** | Covers valid NL, multi-action, clarification, prompt injection, and trade |
| **Rule Engine & Hardening (`make eval`)** | **12 / 12 & 12 / 12 (100.0%)** | Zero rule or item-conservation violations |
| **60-Turn Long Session (Mock)** | **59 / 60 actions, `game_won=True`** | `0` invariant violations; latency flat (`0.02 ms` → `0.01 ms`) |
| **Live `qwen3:4b` Playthrough** | **25 turns, `game_won=True`** | Session `fdd8677e-9f74-40ab-930c-f63c81e6823f` (23/25 succeeded; `p50 = 13,747.2 ms`, `p90 = 14,408.9 ms`) |

Full mock and live verification records are stored in [`eval_results.json`](eval_results.json).

---

## Known Limitations & Project Docs

- `eval/eval_runner.py` (`make eval`) runs in **mock mode** by default; live `qwen3:4b` accuracy and latency were verified via targeted live parser probes and a full 25-turn manual playthrough.
- Live `qwen3:4b` turns take ~12–15 seconds on local hardware, and small 4B models can occasionally request clarification or hit a rule precondition on verbose phrasings.
- **Additional Documentation:**
  - [`BRIEF.md`](BRIEF.md) — Product brief, scope cuts, and next steps
  - [`DECISIONS.md`](DECISIONS.md) — Key architecture and schema decisions
  - [`AI_LOG.md`](AI_LOG.md) — AI tools, example prompts, live `qwen3:4b` failure debugging, and time log
  - [`RULES.md`](RULES.md) — Deterministic game rules and invariants
