# The Last Beacon — AI Game Master

An atmospheric coastal lighthouse text adventure powered by a deterministic Python/FastAPI rule engine, SQLite persistence, local Ollama (`qwen3:4b`) LLM parsing & narration, and a React + Vite + Tailwind CSS frontend.

## Development Setup

### 1. Backend (FastAPI)

Create and activate a Python virtual environment, install dependencies, and copy `.env.example` to `.env`:

```bash
cp .env.example .env
pip install -r requirements.txt  # or install fastapi, uvicorn, pydantic, pyyaml, httpx, sqlalchemy, pytest
```

Run the FastAPI backend from the project root:

```bash
python -m uvicorn src.api.app:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

> **Note:** Set `MOCK_LLM=1` in `.env` (the default in `.env.example`) to run without a live Ollama server, or set `MOCK_LLM=0` with Ollama running `qwen3:4b` (`LLM_TIMEOUT=30.0`).

### 2. Frontend (React + Vite + Tailwind CSS)

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite runs at `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000`.

## Production Build & Single-Server Deployment

Build the production frontend bundle into `frontend/dist/`:

```bash
cd frontend
npm run build
```

Then launch FastAPI from the **project root** (`PeopleHum/`). FastAPI automatically detects `frontend/dist/`, serves the SPA at `/`, serves static assets under `/assets/`, and keeps all API endpoints under `/api/`:

```bash
python -m uvicorn src.api.app:app --app-dir backend --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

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
