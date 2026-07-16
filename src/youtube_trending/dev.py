"""Local development orchestrator.

Runs the FastAPI backend and the Vite dev server in parallel from a single
command. Phase 1: minimal version that spawns both as subprocesses and forwards
signals. Phase 6 will harden this (graceful shutdown, log streaming, port
collision detection, etc.).
"""

from __future__ import annotations

import signal
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def main() -> int:
    """Start backend + frontend, wait for either to exit, then clean up."""
    backend_cmd = [
        "uv",
        "run",
        "fastapi",
        "dev",
        "src/youtube_trending/main.py",
        "--port",
        "8000",
    ]
    frontend_cmd = ["npm", "run", "dev"]

    print("→ starting backend (port 8000) + frontend (port 5173)")
    print("  press Ctrl+C to stop both\n")

    backend = subprocess.Popen(  # noqa: S603
        backend_cmd, cwd=PROJECT_ROOT
    )
    frontend = subprocess.Popen(  # noqa: S603
        frontend_cmd, cwd=FRONTEND_DIR
    )

    def shutdown(_signum: int | None = None, _frame: object | None = None) -> None:
        for proc, label in ((backend, "backend"), (frontend, "frontend")):
            if proc.poll() is None:
                print(f"\n→ stopping {label}…")
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            time.sleep(1)
            if backend.poll() is not None:
                print(f"✗ backend exited with code {backend.returncode}")
                shutdown()
                return backend.returncode or 1
            if frontend.poll() is not None:
                print(f"✗ frontend exited with code {frontend.returncode}")
                shutdown()
                return frontend.returncode or 1
    except KeyboardInterrupt:
        shutdown()
        return 0


if __name__ == "__main__":
    sys.exit(main())
