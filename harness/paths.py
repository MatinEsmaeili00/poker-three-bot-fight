"""Where the unchanged original repositories live (see pins.txt and setup.sh)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"
SERVER = VENDOR / "ai-poker-server"
APEX = VENDOR / "poker-tournament-ai"
TEXAS = VENDOR / "texas-bot"
CHALLENGER = VENDOR / "csc4444-poker-challenger"
RESULTS = ROOT / "results"
RUNS = ROOT / "runs"


def read_pins():
    """folder -> (commit, url) from pins.txt."""
    pins = {}
    for line in (ROOT / "pins.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            folder, commit, url = line.split()
            pins[folder] = (commit, url)
    return pins


def add_to_path():
    """Make `app` (server), `apex`, `holdem_bot` and `bot` (challenger) importable.

    The four package names do not collide, so the code is imported exactly as each
    repository ships it. Nothing is copied or edited.
    """
    for path in (SERVER, APEX, TEXAS, CHALLENGER):
        if not path.is_dir():
            raise SystemExit(f"missing {path}: run ./setup.sh first")
        if str(path) not in sys.path:
            sys.path.append(str(path))
