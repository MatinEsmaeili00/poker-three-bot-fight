"""Measure each bot's habits from the recorded games (every player's cards are known).

    python -m harness.habits results/offline-10k

Writes habits.json next to the games. Every number is a plain share, e.g. "when nobody has
raised yet before the flop, Apex raises 31% of the time".
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .analyze import BOTS, load_games
from .engine import Card, PokerEngine, Suit

SUITS = {"H": Suit.HEARTS, "D": Suit.DIAMONDS, "C": Suit.CLUBS, "S": Suit.SPADES}
RANKS = {"J": 11, "Q": 12, "K": 13, "A": 14}


def parse(cards):
    out, i = [], 0
    while i < len(cards):
        n = 3 if cards[i:i + 2] == "10" else 2
        r, s = cards[i:i + n - 1], cards[i + n - 1]
        out.append(Card(RANKS.get(r) or int(r), SUITS[s]))
        i += n
    return out


def board_only(board):
    """Made-hand category of the board alone (0 nothing, 1 pair, 2 two pair, 3 trips, 6 full house, 7 quads)."""
    if len(board) >= 5:
        return PokerEngine.evaluate_best_hand(board)[0]
    counts = sorted(Counter(c.rank for c in board).values(), reverse=True)
    if counts[0] == 4:
        return 7
    if counts[0] == 3:
        return 3
    if counts[0] == 2:
        return 2 if len(counts) > 1 and counts[1] == 2 else 1
    return 0


def strength(hole, board):
    """'nothing' (cards don't improve on the board; draws count as nothing), 'pair', 'strong' (two pair or better)."""
    cat = PokerEngine.evaluate_best_hand(hole + board)[0]
    if cat <= board_only(board):
        return "nothing"
    return "pair" if cat == 1 else "strong"


def habits(games):
    c = {b: Counter() for b in BOTS}
    lead = {b: Counter() for b in BOTS}
    for g in games:
        for h in g["hands"]:
            hole = {p: parse(x) for p, x in h["hole"].items()}
            board = parse(h.get("board", ""))
            seen = {"P": 0, "F": 3, "T": 4, "R": 5}
            bets = defaultdict(int)
            bets[h["sb"]] = min(10, h["start"][h["sb"]])
            bets[h["bb"]] = min(20, h["start"][h["bb"]])
            current, street, raises = 20, "P", 0
            first_pre = set()
            hands_left = 100 - h["n"]
            for p in h["hole"]:
                others = sum(s for q, s in h["start"].items() if q != p)
                if p in BOTS and h["start"][p] > others + 30 + 40 * hands_left:
                    lead[p]["hands"] += 1
            for a in h["actions"]:
                st, who, act = a[0], a[1], a[2]
                if who not in BOTS:
                    continue
                if st != street:
                    street, current, raises = st, 0, 0
                    bets = defaultdict(int)
                k = c[who]
                facing = current > bets[who]
                stack_before = h["start"][who]          # not exact mid-hand, only used for all-in test below
                if st == "P" and who not in first_pre:
                    first_pre.add(who)
                    if current <= 20:                   # nobody has raised yet
                        k["pre_unopened"] += 1
                        k["pre_open_raise"] += act == "raise"
                        k["pre_limp"] += act == "call"
                        k["pre_fold_unopened"] += act == "fold"
                    else:
                        k["pre_facing_raise"] += 1
                        k["pre_fold_to_raise"] += act == "fold"
                        k["pre_call_raise"] += act == "call"
                        k["pre_reraise"] += act == "raise"
                if st != "P":
                    s = strength(hole[who], board[:seen[st]])
                    if not facing:
                        k["post_no_bet"] += 1
                        k["post_bet"] += act == "raise"
                        if act == "raise":
                            k[f"post_bet_{s}"] += 1
                    else:
                        k["post_facing_bet"] += 1
                        k["post_fold_to_bet"] += act == "fold"
                        k["post_call_bet"] += act == "call"
                        k["post_raise_bet"] += act == "raise"
                        if act == "raise":
                            k[f"post_bet_{s}"] += 1
                if act == "raise":
                    bets[who] = a[4]
                    current = a[4]
                    raises += 1
                elif act == "call":
                    bets[who] += a[3]
                if hands_left >= 0:
                    others = sum(s for q, s in h["start"].items() if q != who)
                    if h["start"][who] > others + 30 + 40 * hands_left:
                        lead[who]["actions"] += 1
                        lead[who]["passive"] += act in ("check", "fold")
            for p in h["hole"]:
                if p not in BOTS:
                    continue
                k = c[p]
                k["hands"] += 1
                put = h["start"][p] - h["end"].get(p, 0) + h["won"].get(p, 0)    # chips p put in this hand
                if put >= h["start"][p] and h["start"][p] > 0:
                    k["all_in"] += 1
                    k["all_in_won"] += h["won"].get(p, 0) > 0
                folded = any(x[1] == p and x[2] == "fold" for x in h["actions"])
                if h["showdown"] and not folded:
                    k["showdown"] += 1
                    k["showdown_won"] += h["won"].get(p, 0) > 0
                if h["won"].get(p, 0) and not h["showdown"]:
                    k["won_no_showdown"] += 1
    out = {}
    for b in BOTS:
        k = c[b]

        def r(x, y):
            return k[x] / k[y] if k[y] else None
        post_bets = k["post_bet_nothing"] + k["post_bet_pair"] + k["post_bet_strong"]
        out[b] = {
            "hands": k["hands"],
            "open_raise": r("pre_open_raise", "pre_unopened"), "limp": r("pre_limp", "pre_unopened"),
            "fold_unopened": r("pre_fold_unopened", "pre_unopened"),
            "fold_to_preflop_raise": r("pre_fold_to_raise", "pre_facing_raise"),
            "call_preflop_raise": r("pre_call_raise", "pre_facing_raise"),
            "reraise_preflop": r("pre_reraise", "pre_facing_raise"),
            "bet_when_checked_to": r("post_bet", "post_no_bet"),
            "fold_to_bet": r("post_fold_to_bet", "post_facing_bet"),
            "call_bet": r("post_call_bet", "post_facing_bet"),
            "raise_bet": r("post_raise_bet", "post_facing_bet"),
            "postflop_bets_with_nothing": k["post_bet_nothing"] / post_bets if post_bets else None,
            "postflop_bets_with_pair": k["post_bet_pair"] / post_bets if post_bets else None,
            "postflop_bets_with_strong": k["post_bet_strong"] / post_bets if post_bets else None,
            "all_in_per_100_hands": 100 * k["all_in"] / k["hands"], "all_in_won": r("all_in_won", "all_in"),
            "showdown_per_100_hands": 100 * k["showdown"] / k["hands"], "showdown_won": r("showdown_won", "showdown"),
            "won_without_showdown_per_100_hands": 100 * k["won_no_showdown"] / k["hands"],
            "hands_with_safe_lead": lead[b]["hands"],
            "passive_with_safe_lead": lead[b]["passive"] / lead[b]["actions"] if lead[b]["actions"] else None,
        }
    return out


def lock_ins(games, bot="challenger"):
    """Games the bot won at hand 100 after reaching a lead nobody could catch (its rule)."""
    rows = []
    for g in games:
        if bot not in g["winners"] or g["hands_played"] < 100:
            continue
        locked = None
        for h in g["hands"]:
            others = sum(s for q, s in h["start"].items() if q != bot)
            if h["start"].get(bot, 0) > others + 30 + 40 * (100 - h["n"]):
                locked = h["n"]
                break
        rows.append(locked)
    reached = [x for x in rows if x is not None]
    return {"wins_at_hand_100": len(rows), "lead_locked": len(reached),
            "median_lock_hand": sorted(reached)[len(reached) // 2] if reached else None}


def heads_up(games):
    """After the first bot is knocked out, the other two play heads-up. Who wins those endings?"""
    out = {}
    for gone in BOTS:
        left = [b for b in BOTS if b != gone]
        rows = []
        for g in games:
            for h in g["hands"]:
                busted = [p for p in h["end"] if h["end"][p] == 0 and h["start"][p] > 0]
                if busted:
                    if busted == [gone]:
                        rows.append((g, h))
                    break
        key = f"{left[0]}_vs_{left[1]}"
        r = {"games": len(rows), "share_of_all_games": len(rows) / len(games),
             "wins": {b: sum(1 / len(g["winners"]) for g, _ in rows if b in g["winners"]) for b in left}}
        for b in left:
            led = [(g, h) for g, h in rows if h["end"][b] > h["end"][[x for x in left if x != b][0]]]
            r[f"{b}_led_at_start"] = len(led)
            r[f"{b}_won_when_leading"] = sum(1 for g, _ in led if b in g["winners"])
        out[key] = r
    return out


def main(argv=None):
    folder = Path((argv or sys.argv[1:])[0])
    games = load_games(folder)
    out = {"habits": habits(games), "challenger_lock_ins": lock_ins(games), "apex_lock_ins": lock_ins(games, "apex"),
           "texas_lock_ins": lock_ins(games, "texas"), "heads_up_endings": heads_up(games)}
    (folder / "habits.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
