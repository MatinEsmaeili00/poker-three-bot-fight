"""Print a recorded game as a readable hand history.

    python -m harness.show results/live-1k 17            # game 17
    python -m harness.show results/live-1k 17 --hands 5  # only its first 5 hands
"""

import argparse
import gzip
import json
from pathlib import Path

from .analyze import LABEL

STREETS = {"P": "Preflop", "F": "Flop", "T": "Turn", "R": "River"}
BOARD_AT = {"F": 3, "T": 4, "R": 5}


def find_game(folder, number):
    for path in sorted(Path(folder).glob("games-*.jsonl.gz")):
        with gzip.open(path, "rt") as f:
            for line in f:
                if f'"game":{number},' in line[:40]:
                    return json.loads(line)
    raise SystemExit(f"game {number} not found in {folder}")


def split_cards(s):
    out, i = [], 0
    while i < len(s):
        n = 3 if s[i:i + 2] == "10" else 2
        out.append(s[i:i + n])
        i += n
    return out


def name(pid):
    return LABEL.get(pid, pid)


def render(g, max_hands=None):
    L = [f"Game {g['game']}  deck seed {g['deck_seed']}  seats: " + ", ".join(f"{i + 1}. {name(p)}" for i, p in enumerate(g["order"])),
         f"Final: " + ", ".join(f"{name(p)} {s}" for p, s in sorted(g["final"].items(), key=lambda x: -x[1]))
         + f"   winner: {', '.join(name(w) for w in g['winners'])}   hands: {g['hands_played']}", ""]
    for h in g["hands"][:max_hands]:
        board = split_cards(h.get("board", ""))
        L.append(f"--- Hand {h['n']}  button {name(h['button'])}, small blind {name(h['sb'])}, big blind {name(h['bb'])}")
        L.append("    " + "   ".join(f"{name(p)} {h['start'][p]} [{' '.join(split_cards(c))}]" for p, c in h["hole"].items()))
        street = None
        for a in h["actions"]:
            if a[0] != street:
                street = a[0]
                shown = f"  [{' '.join(board[:BOARD_AT[street]])}]" if street in BOARD_AT else ""
                L.append(f"  {STREETS[street]}{shown}")
            who, act, chips = name(a[1]), a[2], a[3]
            text = {"fold": "folds", "check": "checks", "call": f"calls {chips}",
                    "raise": f"raises to {a[4] if len(a) > 4 and isinstance(a[4], int) else chips}"}[act]
            flags = [x for x in a[4:] if isinstance(x, str)]
            L.append(f"    {who} {text}" + (f"  ({', '.join(flags)})" if flags else ""))
        if board and (not h["actions"] or BOARD_AT.get(h["actions"][-1][0], 0) < len(board)):
            L.append(f"  Board runs out: [{' '.join(board)}]")
        won = ", ".join(f"{name(p)} wins {c}" for p, c in h["won"].items())
        L.append(f"  {'Showdown' if h['showdown'] else 'No showdown'}: pot {h['pot']}, {won}")
        L.append("  Stacks: " + ", ".join(f"{name(p)} {s}" for p, s in h["end"].items()))
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("game", type=int)
    ap.add_argument("--hands", type=int)
    args = ap.parse_args(argv)
    print(render(find_game(args.folder, args.game), args.hands))


if __name__ == "__main__":
    main()
