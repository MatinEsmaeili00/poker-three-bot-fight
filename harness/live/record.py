"""Server flight log (harness/live/serve.py) -> game record in the offline arena's format.

Timing per decision = time from the server event that gave the bot its turn (deal or the
previous action) to the server accepting the bot's action, as the server saw it. A check/fold
accepted 5 s or more after the turn began is the server's timeout rule acting.
"""

import json

STREET = {"PREFLOP": "P", "FLOP": "F", "TURN": "T", "RIVER": "R"}
TIMEOUT_S = 4.95


def load_events(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def to_record(events, game, order, deck_seed, seconds=None):
    stats = {name: {"decisions": 0, "ms_total": 0.0, "ms_max": 0.0, "illegal": 0, "fallback_after_reject": 0,
                    "timeouts": 0, "no_response": 0, "crashed": False, "problems": {}} for name in order}
    hands, hand = [], None
    turn_start = None
    rejected = set()
    complete = False
    last_end = {name: 1000 for name in order}
    for ev in events:
        kind = ev["ev"]
        if kind == "deal":
            hand = {"n": ev["hand"], "button": ev["button"], "sb": ev["sb"], "bb": ev["bb"],
                    "start": ev["start"], "hole": ev["hole"], "actions": []}
            turn_start, rejected = ev["t"], set()
        elif kind == "act" and ev["player"] is None:      # hand decided by the blinds alone
            pass
        elif kind == "act":
            who = ev["player"]
            if not ev["ok"]:
                stats[who]["illegal"] += 1
                key = f"rejected {ev['action']} {ev['amount']}: {ev['error']}"[:200]
                stats[who]["problems"][key] = stats[who]["problems"].get(key, 0) + 1
                rejected.add(who)
                continue
            phase, bet, stack, current = ev["before"]
            act = ev["action"]
            if act == "call":
                entry = [STREET[phase], who, "call", min(current - bet, stack)]
            elif act in ("raise", "bet"):
                entry = [STREET[phase], who, "raise", ev["amount"] - bet, ev["amount"]]
            else:
                entry = [STREET[phase], who, act, 0]
            secs = ev["t"] - turn_start
            st = stats[who]
            st["decisions"] += 1
            st["ms_total"] += secs * 1000
            st["ms_max"] = max(st["ms_max"], secs * 1000)
            if secs >= TIMEOUT_S and act in ("check", "fold"):
                entry.append("timeout")
                st["timeouts"] += 1
            if who in rejected:
                entry.append("after-reject")
                st["fallback_after_reject"] += 1
                rejected.discard(who)
            hand["actions"].append(entry)
            turn_start = ev["t"]
        elif kind == "leave":
            if not complete and ev["player"] in stats:
                stats[ev["player"]]["crashed"] = True
            continue
        if kind == "act" and ev.get("phase") in ("WAITING", "SHOWDOWN"):
            last = ev["last"] or {}
            hand["board"] = ev["board"]
            hand["showdown"] = ev["phase"] == "SHOWDOWN"
            hand["pot"] = last.get("pot")
            hand["won"] = last.get("payouts") or ({last["winners"][0]: last.get("pot")} if last.get("winners") else {})
            if ev["phase"] == "WAITING":
                hand["end"] = ev["end"]
                last_end = ev["end"]
                complete = ev.get("complete", False)
                hands.append(hand)
                hand = None
        elif kind == "payout" and hand is not None:
            hand["end"] = ev["end"]
            last_end = ev["end"]
            complete = ev.get("complete", False)
            hands.append(hand)
            hand = None
    final = {name: last_end.get(name, 0) for name in order}
    best = max(final.values())
    winners = [n for n, s in final.items() if s == best]
    ordered = sorted(final.values(), reverse=True)
    place = {n: (ordered.index(s) + len(ordered) - 1 - ordered[::-1].index(s)) / 2 + 1 for n, s in final.items()}
    for st in stats.values():
        st["no_response"] = 0      # online a silent bot and a slow one look the same: both are "timeouts"
        st["ms_total"] = round(st["ms_total"], 1)
        st["ms_max"] = round(st["ms_max"], 1)
        if not st["problems"]:
            del st["problems"]
    return {"game": game, "order": list(order), "deck_seed": deck_seed, "hands_played": len(hands),
            "final": final, "winners": winners, "place": place,
            "busted": [n for n, s in final.items() if s == 0], "complete": complete,
            "seconds": seconds, "stats": stats, "hands": hands}
