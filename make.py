#!/usr/bin/env python3
"""
make.py — Build/test/eval runner for The Last Beacon (Windows-compatible Makefile substitute).

Usage:
    python make.py run           Start FastAPI server on port 8000 (UI at /)
    python make.py test          Run backend + frontend tests
    python make.py eval          Run the evaluation runner (Mock LLM)
    python make.py eval --live   Run evaluation runner with live Ollama
    python make.py build         Build the production frontend
    python make.py lint          Run basic import checks
    python make.py help          Show this help
"""

import sys
import subprocess
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
EVAL_RUNNER = ROOT / "eval" / "eval_runner.py"


def run(cmd: list, cwd=None, check=True):
    """Run a command, stream output, and return the exit code."""
    print(f"\n$ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, cwd=cwd or ROOT)
    if check and result.returncode != 0:
        print(f"\n[FAIL] Command exited with code {result.returncode}")
        sys.exit(result.returncode)
    return result.returncode


def cmd_test():
    """Run backend pytest + frontend vitest."""
    print("=" * 60)
    print("RUNNING BACKEND TESTS")
    print("=" * 60)
    run([sys.executable, "-m", "pytest", "-v", "--tb=short"], cwd=ROOT)

    print("\n" + "=" * 60)
    print("RUNNING FRONTEND TESTS")
    print("=" * 60)
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    code = run([npm, "run", "test", "--", "--run"], cwd=FRONTEND_DIR, check=False)
    if code != 0:
        print("[WARN] Frontend tests reported failures or were not found.")

    print("\n[OK] All test suites completed.")


def cmd_eval(extra_args):
    """Run the evaluation runner."""
    print("=" * 60)
    print("RUNNING EVALUATION RUNNER")
    print("=" * 60)
    run([sys.executable, str(EVAL_RUNNER)] + extra_args, cwd=ROOT)


def cmd_build():
    """Build the production frontend."""
    print("=" * 60)
    print("BUILDING FRONTEND")
    print("=" * 60)
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    run([npm, "run", "build"], cwd=FRONTEND_DIR)
    print("\n[OK] Frontend production build complete.")


def cmd_lint():
    """Quick import check on backend source modules."""
    print("=" * 60)
    print("IMPORT LINT CHECK")
    print("=" * 60)
    modules = [
        "src.engine.world_loader",
        "src.engine.rule_engine",
        "src.engine.orchestrator",
        "src.llm.client",
        "src.llm.parser",
        "src.api.app",
        "src.db.database",
        "src.db.models",
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(BACKEND_DIR)
    for mod in modules:
        result = subprocess.run(
            [sys.executable, "-c", f"import {mod}; print('  OK: {mod}')"],
            cwd=ROOT, env=env,
        )
        if result.returncode != 0:
            print(f"  FAIL: {mod}")
            sys.exit(1)
    print("\n[OK] All imports successful.")


def cmd_run():
    """Start the FastAPI backend (and production SPA if built) on port 8000."""
    print("=" * 60)
    print("STARTING THE LAST BEACON SERVER (http://127.0.0.1:8000)")
    print("=" * 60)
    run(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.api.app:app",
            "--app-dir",
            str(BACKEND_DIR),
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ],
        cwd=ROOT,
    )


def cmd_help():
    print(__doc__)


COMMANDS = {
    "run": cmd_run,
    "test": cmd_test,
    "build": cmd_build,
    "lint": cmd_lint,
    "help": cmd_help,
}


def main():
    args = sys.argv[1:]
    if not args or args[0] == "help":
        cmd_help()
        return

    target = args[0]

    if target == "eval":
        cmd_eval(args[1:])
    elif target in COMMANDS:
        COMMANDS[target]()
    else:
        print(f"[ERROR] Unknown target: '{target}'")
        print("Run 'python make.py help' to see available targets.")
        sys.exit(1)


if __name__ == "__main__":
    main()
