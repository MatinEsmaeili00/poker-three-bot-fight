"""Deterministic test bots for the online-vs-offline check.

The three real bots use timed Monte Carlo and their own random seeds, so two runs of the same
deal can differ. These scripted bots choose from a hash of what they see, so the same deal must
produce the same game online and offline, action for action. They deliberately exercise the
server's edge cases: all-ins and side pots, min-raises, raises the server rejects (too small,
checking into a bet) followed by a fallback, and turns left unanswered so the 5 s timeout rule
acts.

    python -m harness.live.scripted s1 ws://127.0.0.1:8101/ws     # live client
"""

import asyncio
import hashlib
import json
import sys

STYLES = {  # fold, all-in, raise, bad (illegal), silent (no answer -> server timeout)
    "s1": (0.20, 0.06, 0.20, 0.03, 0.004),
    "s2": (0.10, 0.10, 0.30, 0.03, 0.004),
    "s3": (0.30, 0.03, 0.12, 0.03, 0.004),
    # calmer trio: long games (all streets, up to 100 hands) and more silent turns
    "s4": (0.25, 0.008, 0.15, 0.03, 0.008),
    "s5": (0.12, 0.015, 0.25, 0.03, 0.008),
    "s6": (0.35, 0.005, 0.10, 0.03, 0.008),
    # price-aware trio: usually folds to bets over a quarter of its stack, so games run to the
    # 100-hand limit and through heads-up endings (7th value = chance of folding to such a bet)
    "s7": (0.15, 0.004, 0.15, 0.03, 0.006, 0.85),
    "s8": (0.10, 0.006, 0.20, 0.03, 0.006, 0.75),
    "s9": (0.25, 0.002, 0.10, 0.03, 0.006, 0.90),
}


def _u(*parts):
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2 ** 64


def signature(state, me):
    p = next(x for x in state["players"] if x["id"] == me)
    return (state["hand_number"], state["phase"], state["current_bet"], state["pot"], p["bet"], p["stack"],
            tuple(c["label"] for c in state["community_cards"]))


def decide(state, me):
    """The scripted choice: an action dict, or None to stay silent."""
    p = next(x for x in state["players"] if x["id"] == me)
    fold, allin, raise_, bad, silent, fold_big = (STYLES[me] + (0.0,))[:6]
    cards = "".join(c["label"] for c in p["hole_cards"])
    r = _u(me, signature(state, me), cards)
    to_call = state["current_bet"] - p["bet"]
    top = p["bet"] + p["stack"]
    if r < silent:
        return None
    if fold_big and to_call > p["stack"] / 4 and _u("big", me, signature(state, me), cards) < fold_big:
        return {"action": "fold"}
    r = (r - silent) / (1 - silent)
    if r < bad:
        if to_call > 0:
            return {"action": "check"}                          # rejected: facing a bet
        return {"action": "raise", "amount": state["current_bet"] + max(1, state["minimum_raise"] // 2)}
    r -= bad
    if to_call > 0 and r < fold:
        return {"action": "fold"}
    r -= fold
    if r < allin:
        return {"action": "raise", "amount": top}
    r -= allin
    if r < raise_:
        target = state["current_bet"] + max(state["minimum_raise"], state["pot"] // 2)
        return {"action": "raise", "amount": min(target, top)}
    return {"action": "check" if to_call == 0 else "call"}


def fallback(state, me):
    p = next(x for x in state["players"] if x["id"] == me)
    return {"action": "check" if p["bet"] == state["current_bet"] else "fold"}


class ScriptedSeat:
    """Offline seat with the same message handling as the live client below."""

    def __init__(self, player_id, seed=None):
        self.player_id = player_id
        self.answered = None
        self.last = None
        self.bot = None

    def on_state(self, state):
        self.last = state
        if state["current_turn"] != self.player_id:
            return None
        sig = signature(state, self.player_id)
        if sig == self.answered:
            return None
        self.answered = sig
        return decide(state, self.player_id)

    def on_result(self, ok):
        if ok or self.last is None or self.last["current_turn"] != self.player_id:
            return None
        return fallback(self.last, self.player_id)


async def run(player_id, url):
    import websockets
    seat = ScriptedSeat(player_id)
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps({"type": "join", "player_id": player_id, "name": player_id}))
        async for raw in ws:
            msg = json.loads(raw)
            if msg["type"] == "state":
                action = seat.on_state(msg["payload"])
            elif msg["type"] == "action_result":
                action = seat.on_result(msg["payload"]["ok"])
            else:
                continue
            if action is not None:
                await ws.send(json.dumps({"type": "action", **action}))


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1], sys.argv[2]))
