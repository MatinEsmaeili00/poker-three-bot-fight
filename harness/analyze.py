"""Summarize recorded games: who wins, by how much, how they play, and any rule problems.

    python -m harness.analyze results/offline-1k

Win rate = share of games finished with the most chips (ties share the win; 33.3% = average).
95% intervals use the deck seed as the unit: the 6 seatings of one deck are averaged first,
because they share cards and are not independent.
"""

import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

BOTS = ("apex", "texas", "challenger")
LABEL = {"apex": "Apex", "texas": "texas-bot", "challenger": "challenger"}


def load_games(folder):
    games = []
    for path in sorted(Path(folder).glob("games-*.jsonl.gz")):
        with gzip.open(path, "rt") as f:
            games.extend(json.loads(line) for line in f)
    return games


def mean_ci(values):
    n = len(values)
    if n == 0:
        return None, None
    m = sum(values) / n
    if n < 2:
        return m, None
    var = sum((v - m) ** 2 for v in values) / (n - 1)
    return m, 1.96 * math.sqrt(var / n)


def by_seed(games, fn):
    """Average fn(game) over the games of each deck seed, one value per seed."""
    groups = defaultdict(list)
    for g in games:
        groups[g["deck_seed"]].append(fn(g))
    return [sum(v) / len(v) for v in groups.values()]


def style(games):
    """Per-bot play statistics from the hand records."""
    s = {b: defaultdict(float) for b in BOTS}
    for g in games:
        for h in g["hands"]:
            dealt = h["hole"].keys()
            pre = defaultdict(set)
            post = defaultdict(lambda: defaultdict(int))
            for a in h["actions"]:
                street, who, act = a[0], a[1], a[2]
                if street == "P":
                    pre[who].add(act)
                else:
                    post[who][act] += 1
            for b in dealt:
                st = s[b]
                st["hands"] += 1
                if pre[b] & {"call", "raise"}:
                    st["vpip"] += 1
                if "raise" in pre[b]:
                    st["pfr"] += 1
                st["post_raises"] += post[b]["raise"]
                st["post_calls"] += post[b]["call"]
                st["post_checks"] += post[b]["check"]
                st["post_folds"] += post[b]["fold"]
                st["net"] += h["end"].get(b, 0) - h["start"].get(b, 0)
                won = h["won"].get(b, 0)
                if h["showdown"] and b in h["hole"] and not any(x[1] == b and x[2] == "fold" for x in h["actions"]):
                    st["showdowns"] += 1
                    st["showdowns_won"] += 1 if won else 0
                if won:
                    st["pots_won"] += 1
    out = {}
    for b, st in s.items():
        n = st["hands"] or 1
        out[b] = {"hands": int(st["hands"]), "vpip": st["vpip"] / n, "pfr": st["pfr"] / n,
                  "postflop_aggression": st["post_raises"] / max(1, st["post_calls"]),
                  "showdowns_per_hand": st["showdowns"] / n,
                  "showdown_win": st["showdowns_won"] / max(1, st["showdowns"]),
                  "pots_won_per_hand": st["pots_won"] / n,
                  "chips_per_hand": st["net"] / n}
    return out


def chip_flow(games):
    """Average chips per game that moved from one bot to another.

    In each hand a loser's chips are split among that hand's winners in proportion to what each
    won. Returns {"a>b": net chips per game that a took from b}."""
    flow = defaultdict(float)
    for g in games:
        for h in g["hands"]:
            net = {p: h["end"].get(p, 0) - h["start"].get(p, 0) for p in h["start"]}
            won = sum(v for v in net.values() if v > 0)
            if not won:
                continue
            for loser, lv in net.items():
                if lv < 0:
                    for winner, wv in net.items():
                        if wv > 0:
                            flow[(loser, winner)] += -lv * wv / won
    n = len(games)
    return {f"{a}>{b}": (flow[(b, a)] - flow[(a, b)]) / n for a in BOTS for b in BOTS if a < b}


def summarize(games):
    n = len(games)
    out = {"games": n, "deck_seeds": len({g["deck_seed"] for g in games}), "bots": {}}
    for b in BOTS:
        m, ci = mean_ci(by_seed(games, lambda g: (1 / len(g["winners"])) if b in g["winners"] else 0.0))
        nm, nci = mean_ci(by_seed(games, lambda g: g["final"][b] - 1000))
        places = defaultdict(int)
        for g in games:
            places[g["place"][b]] += 1
        seat = {}
        for k in range(3):
            sub = [g for g in games if g["order"][k] == b]
            seat[f"seat{k + 1}"] = sum((1 / len(g["winners"])) if b in g["winners"] else 0 for g in sub) / max(1, len(sub))
        st = defaultdict(float)
        for g in games:
            for key, v in g["stats"][b].items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    st[key] = max(st[key], v) if key == "ms_max" else st[key] + v
                elif key == "crashed" and v:
                    st["crashes"] += 1
        out["bots"][b] = {
            "win_rate": m, "win_rate_ci95": ci, "wins": sum((1 / len(g["winners"])) if b in g["winners"] else 0 for g in games),
            "net_chips_per_game": nm, "net_chips_ci95": nci,
            "busted": sum(1 for g in games if b in g["busted"]) / n,
            "mean_place": sum(g["place"][b] for g in games) / n,
            "places": {str(k): v for k, v in sorted(places.items())},
            "win_rate_by_seat": seat,
            "decisions": int(st["decisions"]), "ms_per_decision": st["ms_total"] / max(1, st["decisions"]),
            "ms_max": st["ms_max"], "illegal": int(st["illegal"]), "timeouts": int(st["timeouts"]),
            "no_response": int(st["no_response"]), "crashes": int(st["crashes"]),
            "fallback_after_reject": int(st["fallback_after_reject"])}
    pair = {}
    for a in BOTS:
        for b in BOTS:
            if a < b:
                ahead = sum(1.0 if g["final"][a] > g["final"][b] else 0.5 if g["final"][a] == g["final"][b] else 0.0 for g in games)
                pair[f"{a}>{b}"] = ahead / n
    out["head_to_head"] = pair
    out["hands_per_game"] = sum(g["hands_played"] for g in games) / n
    out["ended_by_bust"] = sum(1 for g in games if len([s for s in g["final"].values() if s > 0]) < 2) / n
    out["went_to_100_hands"] = sum(1 for g in games if g["hands_played"] >= 100) / n
    first_out = defaultdict(int)
    for g in games:
        if g["busted"]:
            # the first bot to bust is the one whose stack reached 0 in the earliest hand
            when = {}
            for h in g["hands"]:
                for b2, s2 in h["end"].items():
                    if s2 == 0 and b2 not in when:
                        when[b2] = h["n"]
            first = min(when.values())
            for b2, w in when.items():
                if w == first:
                    first_out[b2] += 1 / sum(1 for v in when.values() if v == first)
    out["busted_first"] = {b: first_out[b] / n for b in BOTS}
    out["style"] = style(games)
    out["chip_flow"] = chip_flow(games)
    biggest = sorted(((h["pot"] or 0, g["game"], h["n"], h["won"]) for g in games for h in g["hands"]), reverse=True)[:5]
    out["biggest_pots"] = [{"pot": p, "game": gi, "hand": hn, "won": w} for p, gi, hn, w in biggest]
    out["seconds_per_game"] = sum(g["seconds"] for g in games) / n
    return out


def pct(x):
    return f"{100 * x:.1f}%"


START = {"apex": "Apex", "texas": "texas-bot", "challenger": "The challenger"}
MID = {"apex": "Apex", "texas": "texas-bot", "challenger": "the challenger"}


def plain_words(s, order):
    """A paragraph that says what the tables say."""
    b = s["bots"]
    first, second, third = order
    chips = sorted(BOTS, key=lambda x: -b[x]["net_chips_per_game"])
    sep = all(b[x]["win_rate"] - b[x]["win_rate_ci95"] > b[y]["win_rate"] + b[y]["win_rate_ci95"]
              for x, y in ((first, second), (second, third)) if b[x]["win_rate_ci95"] and b[y]["win_rate_ci95"])
    txt = (f"**{START[first]} won the most games: {b[first]['wins']:g} of {s['games']:,} ({pct(b[first]['win_rate'])}).** "
           f"{START[second]} won {pct(b[second]['win_rate'])} and {MID[third]} {pct(b[third]['win_rate'])}. "
           f"With three players, a bot that is no better than the others would win about 1 game in 3 (33.3%). ")
    if sep:
        txt += "The ranking is clear: the uncertainty ranges (±) of the three bots do not overlap, so it is not luck. "
    txt += (f"In chips, {MID[chips[0]]} did best ({b[chips[0]]['net_chips_per_game']:+.0f} chips per game on average) and "
            f"{MID[chips[-1]]} worst ({b[chips[-1]]['net_chips_per_game']:+.0f}). "
            f"Winning chips and winning games are not the same thing: only first place counts, so a bot can win "
            f"many games with a small, protected lead and lose chips in the games it loses. "
            f"{s['went_to_100_hands'] * 100:.0f}% of games went the full 100 hands; the rest ended early because one "
            f"bot won every chip.")
    return txt


def to_markdown(s, title):
    L = [f"# {title}", "",
         f"{s['games']:,} games ({s['deck_seeds']:,} different card deals, each played 6 times so every bot sits in "
         f"every seat with the same cards). 3 players, 1,000 chips each, blinds 10/20, up to 100 hands; "
         f"most chips at the end wins.", ""]
    order = sorted(BOTS, key=lambda b: -s["bots"][b]["win_rate"])
    L += ["## What this means", "", plain_words(s, order), "",
          "How each bot plays, in plain English: [HOW_THEY_PLAY.md](../../HOW_THEY_PLAY.md).", "", "## The numbers", ""]
    L += ["| Bot | Win rate (95% CI) | Wins | Net chips / game (95% CI) | Busted | Mean place |",
          "|---|---|---|---|---|---|"]
    for b in order:
        r = s["bots"][b]
        ci = f" ± {100 * r['win_rate_ci95']:.1f}" if r["win_rate_ci95"] is not None else ""
        nci = f" ± {r['net_chips_ci95']:.0f}" if r["net_chips_ci95"] is not None else ""
        L.append(f"| **{LABEL[b]}** | **{pct(r['win_rate'])}**{ci} | {r['wins']:g} | {r['net_chips_per_game']:+.0f}{nci} | "
                 f"{pct(r['busted'])} | {r['mean_place']:.2f} |")
    ex = s["bots"][order[0]]["win_rate_ci95"] or 0
    L += ["", "*How to read this: \"Win rate\" is the share of games the bot finished with the most chips. "
          f"\"± {100 * ex:.1f}\" means we are 95% sure the true rate is within {100 * ex:.1f} points of the number shown. "
          "\"Net chips\" is the average gain or loss per game (each bot starts with 1,000). "
          "\"Busted\" is how often it lost all its chips. \"Mean place\" is 1 for first, 3 for last.*",
          "", "Head to head (share of games finishing with more chips than the other):", "",
          "| Pair | First ahead |", "|---|---|"]
    for k, v in s["head_to_head"].items():
        a, b = k.split(">")
        L.append(f"| {LABEL[a]} vs {LABEL[b]} | {LABEL[a]} {pct(v)}, {LABEL[b]} {pct(1 - v)} |")
    L += ["", "Chip flow (net chips per game one bot took from the other, summed over all hands):", "",
          "| Pair | Net chips per game |", "|---|---|"]
    for k, v in s["chip_flow"].items():
        a, b = k.split(">")
        winner, loser = (a, b) if v >= 0 else (b, a)
        L.append(f"| {LABEL[a]} vs {LABEL[b]} | {LABEL[winner]} +{abs(v):.0f} from {LABEL[loser]} |")
    L += ["", f"Games: {s['hands_per_game']:.1f} hands on average; {pct(s['ended_by_bust'])} ended early with one "
          f"bot holding every chip; {pct(s['went_to_100_hands'])} went the full 100 hands.", "",
          "Win rate by seat (seat 1 joins first and has the first button):", "",
          "| Bot | Seat 1 | Seat 2 | Seat 3 | Busted first |", "|---|---|---|---|---|"]
    for b in order:
        r = s["bots"][b]["win_rate_by_seat"]
        L.append(f"| {LABEL[b]} | {pct(r['seat1'])} | {pct(r['seat2'])} | {pct(r['seat3'])} | {pct(s['busted_first'][b])} |")
    L += ["", "How they play (per hand dealt):", "",
          "*VPIP = how often it puts chips in before the flop by choice. PFR = how often it raises before the flop. "
          "\"Postflop raises per call\" above 1 means it bets and raises more than it calls. \"Showdowns\" = how "
          "often the hand goes to the end and cards are shown.*", "",
          "| Bot | VPIP | PFR | Postflop raises per call | Showdowns | Showdowns won | Chips / hand |",
          "|---|---|---|---|---|---|---|"]
    for b in order:
        t = s["style"][b]
        L.append(f"| {LABEL[b]} | {pct(t['vpip'])} | {pct(t['pfr'])} | {t['postflop_aggression']:.2f} | "
                 f"{pct(t['showdowns_per_hand'])} | {pct(t['showdown_win'])} | {t['chips_per_hand']:+.1f} |")
    L += ["", "Rules and speed (the server allows 5 s per action):", "",
          "*Illegal = moves the server refused. Timeouts = the bot was too slow and the server acted for it. "
          "Crashes = the bot program stopped. Zeros everywhere mean every bot followed the rules.*", "",
          "| Bot | Decisions | Mean ms | Max ms | Illegal | Timeouts | No answer | Crashes |",
          "|---|---|---|---|---|---|---|---|"]
    for b in order:
        r = s["bots"][b]
        L.append(f"| {LABEL[b]} | {r['decisions']:,} | {r['ms_per_decision']:.1f} | {r['ms_max']:.0f} | {r['illegal']} | "
                 f"{r['timeouts']} | {r['no_response']} | {r['crashes']} |")
    L += [""]
    return "\n".join(L)


def write_summary(folder, title=None):
    folder = Path(folder)
    games = load_games(folder)
    s = summarize(games)
    (folder / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    md = to_markdown(s, title or f"Results: {folder.name}")
    (folder / "summary.md").write_text(md)
    print(md)
    return s


if __name__ == "__main__":
    write_summary(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
