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

> **Note:** Set `MOCK_LLM=true` in `.env` (the default in `.env.example`) to run without a live Ollama server, or set `MOCK_LLM=false` with Ollama running `qwen3:4b`.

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

## Running Tests

### Backend Tests (Pytest)

```bash
python -m pytest -v
```

### Frontend Tests (Vitest)

```bash
cd frontend
npm test
```
