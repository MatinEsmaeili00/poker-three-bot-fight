"""Live vs offline with the real bots: do both give the same results?

    python -m harness.compare results/live-1k results/offline-1k results/live-vs-offline-1k.md

Both runs use the same deck seeds and seatings, so the comparison is paired game by game. The bots'
choices are random (timed Monte Carlo, their own seeds), so single games differ; the totals should
agree within chance. Difference intervals are 95%, with the deck seed as the unit.
"""

import sys
from collections import defaultdict
from pathlib import Path

from .analyze import BOTS, LABEL, load_games, mean_ci, style


def win(g, b):
    return (1 / len(g["winners"])) if b in g["winners"] else 0.0


def compare(live_dir, off_dir):
    live = {g["game"]: g for g in load_games(live_dir)}
    off = {g["game"]: g for g in load_games(off_dir)}
    common = sorted(set(live) & set(off))
    L, O = [live[i] for i in common], [off[i] for i in common]
    rows = []
    for b in BOTS:
        seeds = defaultdict(list)
        for i in common:
            seeds[live[i]["deck_seed"]].append((win(live[i], b), win(off[i], b),
                                                live[i]["final"][b] - off[i]["final"][b]))
        dw = [sum(x[0] - x[1] for x in v) / len(v) for v in seeds.values()]
        dc = [sum(x[2] for x in v) / len(v) for v in seeds.values()]
        mw, cw = mean_ci(dw)
        mc, cc = mean_ci(dc)
        rows.append({"bot": b, "live_win": sum(win(g, b) for g in L) / len(L), "off_win": sum(win(g, b) for g in O) / len(O),
                     "diff": mw, "diff_ci": cw, "live_chips": sum(g["final"][b] - 1000 for g in L) / len(L),
                     "off_chips": sum(g["final"][b] - 1000 for g in O) / len(O), "chip_diff": mc, "chip_diff_ci": cc})
    return common, rows, style(L), style(O), L, O


def to_markdown(common, rows, sl, so, L, O):
    out = [f"# Live server vs offline arena, real bots ({len(common):,} paired games)", "",
           "Same deck seeds and seatings in both runs. Win rate = share of games finished with the most chips.", "",
           "| Bot | Win rate live | Win rate offline | Live − offline (95% CI) | Net chips live | Net chips offline |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        inside = abs(r["diff"]) <= r["diff_ci"]
        out.append(f"| {LABEL[r['bot']]} | {100 * r['live_win']:.1f}% | {100 * r['off_win']:.1f}% | "
                   f"{100 * r['diff']:+.1f} ± {100 * r['diff_ci']:.1f} pp{' (no difference)' if inside else ''} | "
                   f"{r['live_chips']:+.0f} | {r['off_chips']:+.0f} |")
    out += ["", "How each bot plays, live / offline:", "",
            "| Bot | VPIP | PFR | Postflop raises per call | Showdowns per hand | Showdowns won |", "|---|---|---|---|---|---|"]
    for b in BOTS:
        a, c = sl[b], so[b]
        out.append(f"| {LABEL[b]} | {100 * a['vpip']:.1f}% / {100 * c['vpip']:.1f}% | {100 * a['pfr']:.1f}% / {100 * c['pfr']:.1f}% | "
                   f"{a['postflop_aggression']:.2f} / {c['postflop_aggression']:.2f} | "
                   f"{100 * a['showdowns_per_hand']:.1f}% / {100 * c['showdowns_per_hand']:.1f}% | "
                   f"{100 * a['showdown_win']:.1f}% / {100 * c['showdown_win']:.1f}% |")
    hl = sum(g["hands_played"] for g in L) / len(L)
    ho = sum(g["hands_played"] for g in O) / len(O)
    out += ["", f"Hands per game: live {hl:.1f}, offline {ho:.1f}.", ""]
    return "\n".join(out)


def main(argv=None):
    argv = argv or sys.argv[1:]
    md = to_markdown(*compare(argv[0], argv[1]))
    print(md)
    if len(argv) > 2:
        Path(argv[2]).write_text(md)


if __name__ == "__main__":
    main()
