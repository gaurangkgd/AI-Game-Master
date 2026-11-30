# Project Brief — The Last Beacon

## Who the Player Is & What Makes the Game Fun and Fair
- **The Player:** A lone traveler stranded on Stormwatch Bluff during a fierce coastal gale, tasked with exploring the headland, trading salvage with Barnaby the Chandler, unlocking sealed doors, and relighting the extinguished lighthouse beacon.
- **Fun:** Atmospheric prose narration, multi-step environmental puzzles (cleaning the lens, fueling the reservoir, striking the flint in order), and a moody stormy coastal UI with animated lighthouse beam, rain, and ocean waves.
- **Fair:** Every rule in `RULES.md` is deterministic and enforced in Python code (`backend/src/engine/rule_engine.py`), never by the LLM. Inventory capacity (`5`), coin math, item conservation, door locks, and hazards are transparent, state is visible at a glance, and failed LLM/rule calls never corrupt or half-mutate saved progress.

## What We Built (From Scratch — No Starter Kit Provided)
- **Original World & Rules:** `world/world.yaml` (6 interconnected locations, 2 locked doors, 12 items, NPC Barnaby the Chandler, and beacon restoration sequence) and `RULES.md`, plus `eval/sample_sessions.jsonl` and `eval/walkthrough.txt`.
- **Backend & Persistence:** FastAPI (`/api/health`, `/api/new`, `/api/turn`), `TurnOrchestrator` (copy-before-execution), deterministic `DeterministicRuleEngine`, and SQLite persistence (`sessions` + `turn_logs`).
- **Local LLM Integration:** `OllamaClient` (`qwen3:4b`, `think: false`, per-action discriminated union schema, `LLM_TIMEOUT=30.0`), `NarrationGenerator` with reasoning-leakage filter, and `MockLLMClient` (`MOCK_LLM=1`) for offline play/testing.
- **Frontend & Eval Suite:** React + Vite + Tailwind UI with debug panel, Save/Load, quick commands, and `eval/eval_runner.py` + `make.py` / `Makefile`.

## What We Cut & Why
- **Combat, multiplayer, user accounts, and cloud deployment:** Cut to keep scope focused on deterministic rule enforcement, schema-safe 4B parsing, and rock-solid state invariants.
- **Audio / thunder sound effects:** Kept out by default to avoid browser autoplay issues and keep dependencies minimal.
- **Automated 60-turn live Ollama loop in CI:** Kept `make eval` in deterministic `MOCK_LLM=1` mode by default so evaluations run in <2s anywhere, supplementing with a real 25-turn live `qwen3:4b` playthrough and targeted live probes.

## Verified Results
- **Tests (`make test` / `python make.py test`):** **122+ backend pytest** + **5 frontend Vitest** passing.
- **Mock Eval (`make eval` / `python make.py eval`):** Parser **25/25 (100%)**, Rule Engine **12/12 (100%)**, Walkthrough **25/25 (`game_won=True`)**, 60-Turn Session **59/60 actions, 0 invariant violations**, Hardening **12/12 (100%)**.
- **Live `qwen3:4b` Playthrough (`fdd8677e-9f74-40ab-930c-f63c81e6823f`):** 25 NL turns (`game_won=True`, 23/25 succeeded), SQLite turn latency `p50 = 13,747.2 ms`, `p90 = 14,408.9 ms` (nearest-rank), final frontend turn `14,073 ms`.

## What We Would Do Next
- Add an optional `eval --live` latency & accuracy report directly merged into `eval_results.json`.
- Add retry-with-validation-feedback when a 4B model emits `clarification` or malformed JSON, and stream narration tokens via SSE (`FR-16`).
- Record and attach the <=3-minute demo video and screenshots to `README.md`.
