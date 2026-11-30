# Project Brief — The Last Beacon

## Overview
*The Last Beacon* is a deterministic, LLM-assisted text adventure game set in a storm-swept coastal lighthouse complex. A local `qwen3:4b` model (via Ollama) translates natural-language player commands into strictly typed actions and narrates successful outcomes, while a deterministic Python rule engine enforces all game mechanics, state invariants, and SQLite persistence.

## Verified Test & Evaluation Results
- **Automated Test Suite (`python make.py test`):**
  - Backend (Pytest): **122 / 122 passed**
  - Frontend (Vitest): **5 / 5 passed**
- **Mock Evaluation (`python make.py eval`, saved in `eval_results.json` under `"mock"`):**
  - Parser Accuracy (Mock): **25 / 25 (100.0%)**
  - Rule Engine Correctness: **12 / 12 (100.0%)**
  - Walkthrough (Direct & Mock Parser): **25 / 25 steps, `game_won=True`**
  - 60-Turn Long Session (Mock): **59 / 60 actions, `game_won=True`, 0 invariant violations**
  - Hardening (Mock): **12 / 12 (100.0%)**

## Live Ollama `qwen3:4b` Verification & Latency
- **Completed Live Frontend Playthrough:** Session `fdd8677e-9f74-40ab-930c-f63c81e6823f` (`game_over=True`, `game_won=True`, `current_room=lantern_room`), **25 natural-language turns** (**23 / 25** succeeded; 2 turns returned rule/clarification rejections before rephrasing).
- **Live Turn Latency (from read-only `game_master.db` `turn_logs` for the 25-turn winning session):**
  - `min`: `6,727.1 ms`
  - `p50` (median): `13,747.2 ms`
  - `p90`: `14,408.9 ms` (nearest-rank) / `14,482.0 ms` (linear interpolation)
  - `max`: `14,824.0 ms`
  - `mean`: `12,859.0 ms`
  - Final winning frontend turn: `14,030.8 ms` backend (`14,073 ms` displayed in UI).
- **Targeted Live Probes (`qwen3:4b`):** Verified `"Take the brass key and sea amber."`, `"Trade Barnaby the silver locket sell."`, and `"Sell the silver locket to Barnaby."` parse cleanly into complete schema-valid actions.

## Remaining Limitations & Submission Status
- Automated evaluation (`make.py eval`) covers mock mode only; live `qwen3:4b` latency is ~13–14.8s/turn on local hardware.
- **Missing Requirement:** No demo video file is present in the repository (must be recorded separately by the author if required for submission).
