"""Online vs offline: are they the same game?

    python -m harness.verify same-games results/verify/live results/verify/offline
        Scripted (deterministic) bots, same seeds: every hand of every game must be identical:
        hole cards, button and blinds, every action (with timeouts and rejected-then-fallback
        actions), board, payouts and stacks.

    python -m harness.verify replay results/live-1k
        Real bots: each live game's actions are replayed through the offline engine with the same
        deck seed. The offline engine must deal the same hole cards and boards, accept every action
        the live server accepted, and pay the same pots to the same stacks.
"""

import json
import random
import sys
from pathlib import Path

from .analyze import load_games
from .arena import NAMES
from .engine import new_engine

HAND_KEYS = ("n", "button", "sb", "bb", "start", "hole", "actions", "board", "showdown", "pot", "won", "end")


def strip_flags(actions):
    return [[x for x in a if x not in ("timeout", "after-reject")] for a in actions]


def compare_games(a, b):
    """Differences between two records of the same game (empty list = identical)."""
    diffs = []
    for key in ("order", "deck_seed", "hands_played", "final", "winners"):
        if a[key] != b[key]:
            diffs.append(f"{key}: {a[key]} != {b[key]}")
    for ha, hb in zip(a["hands"], b["hands"]):
        for key in HAND_KEYS:
            if ha.get(key) != hb.get(key):
                diffs.append(f"hand {ha['n']} {key}: {ha.get(key)} != {hb.get(key)}")
    return diffs


def replay(record):
    """Replay a recorded game through the offline engine. Returns a list of differences."""
    e = new_engine(random.Random(record["deck_seed"]))
    for name in record["order"]:
        e.add_player(name, NAMES.get(name, name))
    e.match_started = True
    diffs = []
    for h in record["hands"]:
        start = {pid: p.stack for pid, p in e.players.items()}
        e.start_hand()
        hole = {pid: "".join(str(c) for c in p.hole_cards) for pid, p in e.players.items() if p.hole_cards}
        for key, mine in (("n", e.hand_number), ("button", e.dealer), ("sb", e.small_blind_player),
                          ("bb", e.big_blind_player), ("start", start), ("hole", hole)):
            if h[key] != mine:
                diffs.append(f"hand {h['n']} {key}: live {h[key]} offline {mine}")
        for a in strip_flags(h["actions"]):
            who, act = a[1], a[2]
            if e.current_turn != who:
                diffs.append(f"hand {h['n']}: live {who} acted, offline turn is {e.current_turn}")
                break
            r = e.place_action(who, act, a[4] if act == "raise" else 0)
            if not r["ok"]:
                diffs.append(f"hand {h['n']}: offline rejected {a}: {r['error']}")
                break
        payout = e.last_action or {}
        if e.phase == "SHOWDOWN":
            e.finalize_showdown()
        board = "".join(str(c) for c in e.community_cards)
        won = payout.get("payouts") or ({payout["winners"][0]: payout.get("pot")} if payout.get("winners") else {})
        end = {pid: p.stack for pid, p in e.players.items()}
        for key, mine in (("board", board), ("won", won), ("end", end), ("pot", payout.get("pot"))):
            if h[key] != mine:
                diffs.append(f"hand {h['n']} {key}: live {h[key]} offline {mine}")
        if e.phase != "WAITING":
            diffs.append(f"hand {h['n']}: offline hand not finished ({e.phase})")
        if diffs:
            break
    if not diffs and e.match_complete != record.get("complete", e.match_complete):
        diffs.append("match_complete differs")
    return diffs


def same_games(live_dir, offline_dir):
    live = {g["game"]: g for g in load_games(live_dir)}
    off = {g["game"]: g for g in load_games(offline_dir)}
    common = sorted(set(live) & set(off))
    report = {"games_compared": len(common), "identical": 0, "hands": 0, "actions": 0,
              "timeouts": 0, "rejected_then_fallback": 0, "all_in_hands": 0, "side_pot_hands": 0, "different": {}}
    for i in common:
        d = compare_games(live[i], off[i])
        if d:
            report["different"][i] = d[:5]
        else:
            report["identical"] += 1
        for h in live[i]["hands"]:
            report["hands"] += 1
            report["actions"] += len(h["actions"])
            report["timeouts"] += sum(1 for a in h["actions"] if "timeout" in a)
            report["rejected_then_fallback"] += sum(1 for a in h["actions"] if "after-reject" in a)
            if any(a[2] == "raise" and a[3] >= h["start"][a[1]] - 20 for a in h["actions"]):
                report["all_in_hands"] += 1
            if len(h["won"]) > 1:
                report["side_pot_hands"] += 1
    return report


def replay_all(folder):
    games = load_games(folder)
    report = {"games": len(games), "replayed_identically": 0, "hands": 0, "actions": 0, "different": {}}
    for g in games:
        d = replay(g)
        report["hands"] += len(g["hands"])
        report["actions"] += sum(len(h["actions"]) for h in g["hands"])
        if d:
            report["different"][g["game"]] = d[:5]
        else:
            report["replayed_identically"] += 1
    return report


def main(argv=None):
    argv = argv or sys.argv[1:]
    if argv[0] == "same-games":
        report = same_games(argv[1], argv[2])
    elif argv[0] == "replay":
        report = replay_all(argv[1])
    else:
        raise SystemExit(__doc__)
    print(json.dumps(report, indent=1))
    if len(argv) > 3 or (argv[0] == "replay" and len(argv) > 2):
        Path(argv[-1]).write_text(json.dumps(report, indent=1) + "\n")
    return 0 if not report["different"] else 1


if __name__ == "__main__":
    sys.exit(main())
