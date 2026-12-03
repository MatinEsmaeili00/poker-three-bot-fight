"""Tell a recorded game in plain English.

    python -m harness.story results/live-1k 17                 # print game 17
    python -m harness.story results/live-1k 17 --out game.md   # write it to a file

The story starts with a summary (who won, who was knocked out and when, who led the chip count,
the biggest pots, when a lead became impossible to catch), then tells every hand in sentences:
who was dealer, everyone's cards, each action, the board, the showdown with hand names, and the
chip counts after the hand.
"""

import argparse
from pathlib import Path

from .engine import PokerEngine
from .habits import parse
from .show import find_game

NAME = {"apex": "Apex", "texas": "texas-bot", "challenger": "the challenger"}
CAP = {"apex": "Apex", "texas": "texas-bot", "challenger": "The challenger"}
SUIT = {"H": "♥", "D": "♦", "C": "♣", "S": "♠"}
WORD = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
        11: "jack", 12: "queen", 13: "king", 14: "ace"}
PLURAL = {6: "sixes"}
STREET = {"F": "flop", "T": "turn", "R": "river"}
SHOWN = {"F": 3, "T": 4, "R": 5}


def n(p):
    return NAME.get(p, p)


def cap(p):
    return CAP.get(p, p)


def words(r, plural=False):
    w = WORD[r]
    return (PLURAL.get(r) or w + "s") if plural else w


def pretty(cards):
    out, i = [], 0
    while i < len(cards):
        k = 3 if cards[i:i + 2] == "10" else 2
        out.append(cards[i:i + k - 1] + SUIT[cards[i + k - 1]])
        i += k
    return " ".join(out)


def hand_name(hole, board):
    cat, br = PokerEngine.evaluate_best_hand(parse(hole) + parse(board))
    if cat == 0:
        return f"{words(br[0])} high"
    if cat == 1:
        return f"a pair of {words(br[0], True)}"
    if cat == 2:
        return f"two pair, {words(br[0], True)} and {words(br[1], True)}"
    if cat == 3:
        return f"three {words(br[0], True)}"
    if cat == 4:
        return f"a straight, {words(br[0])} high"
    if cat == 5:
        return f"a flush, {words(br[0])} high"
    if cat == 6:
        return f"a full house, {words(br[0], True)} full of {words(br[1], True)}"
    if cat == 7:
        return f"four {words(br[0], True)}"
    return f"a straight flush, {words(br[0])} high"


def chips(x):
    return f"{x:,}"


def tell_hand(h):
    lines = []
    seats = list(h["start"])
    dealt = list(h["hole"])
    if h["button"] == h["sb"]:
        lines.append(f"**Hand {h['n']}.** Only two players are left. {cap(h['button'])} is the dealer and posts the small "
                     f"blind (with two players the dealer does); {n(h['bb'])} posts the big blind.")
    else:
        lines.append(f"**Hand {h['n']}.** {cap(h['button'])} is the dealer; {n(h['sb'])} posts the small blind and "
                     f"{n(h['bb'])} the big blind.")
    lines.append("Cards: " + " · ".join(f"{n(p)} {pretty(h['hole'][p])}" for p in dealt) + ".")
    board = h.get("board", "")
    committed = {p: 0 for p in seats}
    committed[h["sb"]] = min(10, h["start"][h["sb"]])
    committed[h["bb"]] = min(20, h["start"][h["bb"]])
    street, current, sentences = "P", 20, []
    street_start = dict(committed)

    def flush_street():
        if sentences:
            label = "Before the flop" if street == "P" else \
                f"{STREET[street].capitalize()} {pretty(board_cards(street))}"
            lines.append(f"{label}: " + ", ".join(sentences) + ".")

    def board_cards(st):
        cards, i, out = board, 0, ""
        for _ in range(SHOWN[st]):
            k = 3 if cards[i:i + 2] == "10" else 2
            out += cards[i:i + k]
            i += k
        return out

    for a in h["actions"]:
        st, who, act = a[0], a[1], a[2]
        if st != street:
            flush_street()
            sentences, street, current = [], st, 0
            street_start = dict(committed)
        flags = [x for x in a[4:] if isinstance(x, str)]
        if act == "fold":
            s = f"{n(who)} folds"
        elif act == "check":
            s = f"{n(who)} checks"
        elif act == "call":
            committed[who] += a[3]
            s = f"{n(who)} calls {chips(a[3])}"
            if committed[who] >= h["start"][who]:
                s += " and is all-in"
        else:
            target = a[4]
            committed[who] = street_start[who] + target
            all_in = committed[who] >= h["start"][who]
            verb = "bets" if (current == 0 and st != "P") else "raises to"
            s = f"{n(who)} {verb} {chips(target)}{', all-in' if all_in else ''}"
            current = target
        if "timeout" in flags:
            s += " (ran out of time: the server did it)"
        if "after-reject" in flags:
            s += " (after the server refused its first move)"
        sentences.append(s)
    flush_street()
    reached = SHOWN.get(street, 0) if h["actions"] else 0
    if board and len(parse(board)) > reached:
        lines.append(f"The rest of the board is dealt: {pretty(board)}.")
    won = h["won"]
    if h["showdown"]:
        live = [p for p in dealt if not any(x[1] == p and x[2] == "fold" for x in h["actions"])]
        shown = "; ".join(f"{n(p)} shows {pretty(h['hole'][p])}, {hand_name(h['hole'][p], board)}" for p in live)
        winners = [p for p, c in won.items() if c]
        if len(winners) == 1:
            gain = h["end"].get(winners[0], 0) - h["start"][winners[0]]
            lines.append(f"Showdown: {shown}. **{cap(winners[0])} wins the pot of {chips(h['pot'])}** "
                         f"(a gain of {chips(gain)} chips).")
        else:
            lines.append(f"Showdown: {shown}. The pot of {chips(h['pot'])} is shared: "
                         + ", ".join(f"{n(p)} gets {chips(c)}" for p, c in won.items()) + ".")
    else:
        p = next(iter(won), None)
        gain = h["end"].get(p, 0) - h["start"][p]
        lines.append(f"Everyone else has folded, so **{n(p)} wins {chips(gain)} chips** without showing its cards.")
    out = [p for p in seats if h["end"].get(p, 0) == 0 and h["start"][p] > 0]
    stacks = " · ".join(f"{n(p)} {chips(h['end'].get(p, 0))}" for p in seats)
    lines.append(f"Chips now: {stacks}." + "".join(f" **{cap(p)} is knocked out.**" for p in out))
    return "\n".join(lines)


def ranges_text(leaders):
    parts, start = [], 0
    for i in range(1, len(leaders) + 1):
        if i == len(leaders) or leaders[i][1] != leaders[start][1]:
            a, b = leaders[start][0], leaders[i - 1][0]
            parts.append(f"{n(leaders[start][1])} (hand{'s' if a != b else ''} {a}{'–' + str(b) if a != b else ''})")
            start = i
    return ", then ".join(parts)


def summary(g):
    order = g["order"]
    lines = []
    w = g["winners"]
    final = " · ".join(f"{n(p)} {chips(s)}" for p, s in sorted(g["final"].items(), key=lambda x: -x[1]))
    if len(w) == 1:
        lines.append(f"**{cap(w[0])} wins this game** after {g['hands_played']} hands. Final chips: {final}.")
    else:
        lines.append(f"**The game ends in a tie** between {' and '.join(n(p) for p in w)}. Final chips: {final}.")
    lines.append(f"Seats: {', '.join(f'{i + 1}. {n(p)}' for i, p in enumerate(order))} "
                 f"(seat 1 is the first dealer; the dealer button moves one seat each hand).")
    knocked = []
    for h in g["hands"]:
        for p in order:
            if h["start"].get(p, 0) > 0 and h["end"].get(p, 0) == 0:
                taker = max(h["won"], key=h["won"].get) if h["won"] else None
                knocked.append(f"{cap(p)} was knocked out in hand {h['n']}" + (f" by {n(taker)}" if taker else ""))
    if knocked:
        lines.append(" ".join(k + "." for k in knocked))
    elif g["hands_played"] >= 100:
        lines.append("Nobody was knocked out, so the game went the full 100 hands and the biggest stack won.")
    leaders = [(h["n"], max(h["end"], key=h["end"].get)) for h in g["hands"]]
    if leaders:
        lines.append(f"Who had the most chips after each hand: {ranges_text(leaders)}.")
    for p in order:
        for h in g["hands"]:
            others = sum(s for q, s in h["start"].items() if q != p)
            if h["start"].get(p, 0) > others + 30 + 40 * (100 - h["n"]):
                acts = [a for x in g["hands"][h["n"] - 1:] for a in x["actions"] if a[1] == p]
                passive = sum(a[2] in ("check", "fold") for a in acts)
                lines.append(f"From hand {h['n']} on, {n(p)}'s lead could not be caught: it had more chips than the "
                             f"others together plus every blind still to come. After that it played {len(acts)} "
                             f"moves, {passive} of them checks or folds.")
                break
    big = sorted(g["hands"], key=lambda h: -(h["pot"] or 0))[:3]
    lines.append("Biggest pots: " + "; ".join(
        f"hand {h['n']}, {chips(h['pot'])} chips to {' and '.join(n(p) for p in h['won'])}" for h in big) + ".")
    return lines


def tell(g):
    md = [f"# Game {g['game']}", ""]
    md += [" ".join(summary(g)[:2]), ""]
    md += ["- " + s for s in summary(g)[2:]]
    md += ["", "## Every hand", ""]
    for h in g["hands"]:
        md += [tell_hand(h), ""]
    return "\n".join(md)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("game", type=int)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    text = tell(find_game(args.folder, args.game))
    if args.out:
        Path(args.out).write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
