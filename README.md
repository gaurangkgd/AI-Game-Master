# The Last Beacon — AI Game Master

An atmospheric coastal lighthouse text adventure powered by a deterministic Python/FastAPI rule engine, SQLite persistence, local Ollama (`qwen3:4b`) LLM parsing & narration, and a React + Vite + Tailwind CSS frontend.

## Quick Start (5 Commands or Fewer)

```bash
cp .env.example .env
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
python make.py run   # or: make run
```

Open `http://127.0.0.1:8000` in your browser.

> **Note:** `MOCK_LLM=1` is the default in `.env.example` so the app runs with no local model. Set `MOCK_LLM=0` in `.env` with Ollama running `qwen3:4b` (`LLM_TIMEOUT=30.0`) for live AI parsing and narration. No starter kit was provided; `world/world.yaml`, `RULES.md`, `eval/sample_sessions.jsonl`, and `eval/walkthrough.txt` were authored for this project.

## Running Tests & Evaluation

### Unified Runner

```bash
python make.py test   # Runs 122 backend pytest tests + 5 frontend Vitest tests
python make.py eval   # Runs mock evaluation suite and writes eval_results.json
```

### Backend Tests (Pytest)

```bash
python -m pytest -v
```

### Frontend Tests (Vitest)

```bash
cd frontend
npm test
```

## Verification Summary & Limitations

- **Automated Test Suite (`python make.py test`):** 122/122 backend tests passed; 5/5 frontend tests passed.
- **Mock Evaluation (`python make.py eval`):** 25/25 parser accuracy, 12/12 rule-engine checks, 25/25 walkthrough (direct & mock parser), 60-turn session (0 invariant violations, `game_won=True`), 12/12 hardening checks.
- **Live Ollama `qwen3:4b` Verification:** Completed a full 25-turn winning playthrough via the frontend (`session_id`: `fdd8677e-9f74-40ab-930c-f63c81e6823f`, `game_won=True`, 23/25 turns succeeded, SQLite backend turn latency `p50 = 13,747 ms`, `p90 = 14,409 ms` nearest-rank / `14,482 ms` interpolated; final frontend turn measured `14,073 ms`).
- **Remaining Limitations:** Live `qwen3:4b` inference runs ~12–15 s/turn on CPU/local GPU and `eval/eval_runner.py` executes in mock mode by default; multi-item / complex natural-language phrasings with small 4B models can still occasionally require user rephrasing if the model chooses `clarification` or fails a rule precondition.
