"""Pick illustrative games and write them as plain-English stories into games-in-english/.

    python -m harness.pick_stories results/live-1k
"""

import json
import sys
from pathlib import Path

from .analyze import load_games
from .paths import ROOT
from .story import summary, tell

OUT = ROOT / "games-in-english"


def safe_from(g, bot):
    for h in g["hands"]:
        others = sum(s for q, s in h["start"].items() if q != bot)
        if h["start"].get(bot, 0) > others + 30 + 40 * (100 - h["n"]):
            return h["n"]
    return None


def middle(items, key):
    items = sorted(items, key=key)
    return items[len(items) // 2] if items else None


def pick(games):
    chosen, used = [], set()

    def add(title, why, g):
        if g is not None and g["game"] not in used:
            used.add(g["game"])
            chosen.append((title, why, g))

    lock = [g for g in games if g["winners"] == ["challenger"] and g["hands_played"] == 100 and safe_from(g, "challenger")]
    add("The challenger gets ahead, then freezes",
        "The challenger's typical win: it builds a lead, and once nobody can catch it, it only checks and folds.",
        middle(lock, lambda g: safe_from(g, "challenger")))
    ko = [g for g in games if g["winners"] == ["apex"] and len(g["busted"]) == 2]
    add("Apex knocks both opponents out",
        "Apex's typical win: it takes big pots and ends the game early with every chip.",
        middle(ko, lambda g: g["hands_played"]))
    thrown = [g for g in games if "apex" not in g["winners"] and safe_from(g, "apex")]
    add("Apex had a safe lead and still lost",
        "Apex reached a lead nobody could catch, kept playing big pots, and lost the game. This is the weak spot "
        "the challenger's 'freeze when safe' rule avoids.",
        min(thrown, key=lambda g: safe_from(g, "apex")) if thrown else None)
    tx = [g for g in games if g["winners"] == ["texas"]]
    add("A texas-bot win", "texas-bot wins: it hits strong hands and gets paid by callers.",
        middle(tx, lambda g: g["hands_played"]))
    full = [g for g in games if g["hands_played"] == 100 and len(g["winners"]) == 1]
    close = min(full, key=lambda g: sorted(g["final"].values())[-1] - sorted(g["final"].values())[-2]) if full else None
    add("The closest finish", "A game that went all 100 hands and was decided by a handful of chips.", close)
    big = max(games, key=lambda g: max(h["pot"] or 0 for h in g["hands"]))
    add("The biggest pot", "The game with the single biggest pot.", big)
    g426 = next((g for g in games if g["game"] == 426), None)      # quoted in HOW_THEY_PLAY.md
    add("Apex gives back a huge heads-up lead to the challenger",
        "Apex was up 2,892 to 108 against the challenger, gave most of it back heads-up, then went all-in "
        "with ace-high and lost.", g426)
    return chosen


def main(argv=None):
    folder = Path((argv or sys.argv[1:])[0])
    games = load_games(folder)
    if not games and (folder / "done").is_dir():                 # a live run still in progress
        games = [json.loads(p.read_text()) for p in sorted((folder / "done").glob("*.json"))]
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("game-*.md"):
        old.unlink()
    live = "live" in folder.name
    index = ["# Games told in plain English", "",
             f"These are {'real-server games (the real server program and each bot' + chr(39) + 's own program)' if live else 'offline games'} "
             f"from `{folder.as_posix().split('results/')[-1]}`, chosen because each one shows something typical or "
             "important about how the bots play. Each page starts with a short summary of the game, then tells every "
             "hand: who was dealer, everyone's cards (in a real game nobody sees the others' cards; we show them so "
             "you can follow), every bet, the shared cards, and who won.", "",
             "Cards are written as rank and suit: A♠ is the ace of spades, 10♥ the ten of hearts, K♦ the king of "
             "diamonds, Q♣ the queen of clubs. Poker words are explained in the "
             "[glossary](../HOW_THEY_PLAY.md#glossary).", "",
             f"Want a different game? Run `.venv/bin/python -m harness.story {folder.as_posix()} NUMBER` "
             f"(any game number from 0 to {max(g['game'] for g in games)}).", ""]
    for title, why, g in pick(games):
        name = f"game-{g['game']:05d}.md"
        (OUT / name).write_text(f"*{title}.* {why}\n\n" + tell(g) + "\n")
        lines = summary(g)
        index += [f"## [{title}]({name})", "", why, "", lines[0], "", *[f"- {x}" for x in lines[2:]], ""]
    (OUT / "README.md").write_text("\n".join(index))
    print("\n".join(index))


if __name__ == "__main__":
    main()
