"""Play one game (a full match) offline on the official engine, the way server.py runs it.

server.py                                       here
---------------------------------------------   ----------------------------------------------
each join -> broadcast_state() to joined bots    lobby state (hand 0) to the bots seated so far
instructor presses Start ("resume")             running = True, match_started = True
_deal_next_hand_after_gap -> start_hand()       start_hand(), then a broadcast
bot's action -> place_action                    the acting bot's reply to the broadcast
  accepted: action_result(ok) to the bot,         on_result(True), then a broadcast
            then broadcast_state()
  rejected: action_result(error) to the bot,      on_result(False), then the same broadcast;
            then broadcast_state() again          the bot's follow-up action is used
no valid action within 5 s -> check, else fold  same rule if a bot answers nothing or takes > 5 s
contested pot: SHOWDOWN broadcast (cards shown)  same, then finalize_showdown() and a broadcast
  then finalize_showdown() -> broadcast
bot process dies -> socket closes ->            a bot that raises is removed the same way
  engine.remove_player() (chips forfeited)        (counted as a crash)
match_complete -> running = False               same; the game ends

A "game" is one match: 1000 chips each, blinds 10/20, up to 100 hands (the server's
config.toml), won by the largest final stack (ties share the win).
"""

import json
import random
import time

from .bots import make_seat
from .engine import SETTINGS, new_engine

NAMES = {"apex": "Apex", "texas": "texas-bot", "challenger": "challenger"}
STREET = {"PREFLOP": "P", "FLOP": "F", "TURN": "T", "RIVER": "R"}


def card(c):
    return str(c)


class Game:
    def __init__(self, order, deck_seed, bot_seeds, timeout=None):
        self.order = list(order)                      # join order = seat order
        self.deck_seed = deck_seed
        self.engine = new_engine(random.Random(deck_seed))
        self.timeout = SETTINGS.turn_timeout_seconds if timeout is None else timeout
        self.seats = {}
        self.connected = []                           # server.py `connections`, in join order
        self.running = False
        self.stats = {name: {"decisions": 0, "ms_total": 0.0, "ms_max": 0.0, "illegal": 0,
                             "fallback_after_reject": 0, "timeouts": 0, "no_response": 0,
                             "crashed": False, "problems": {}} for name in self.order}
        for name in self.order:
            self.seats[name] = make_seat(name, name, bot_seeds.get(name))
        self.hands = []
        self.hand = None

    # ------------------------------------------------------------------ server side
    def controls(self):
        e = self.engine
        if e.match_complete:
            self.running = False
        return {"can_start": e.can_start_hand(), "running": self.running, "paused": False,
                "speed": {"action_delay": 0.0, "showdown_reveal": 0.0}}

    def _problem(self, name, text):
        p = self.stats[name]["problems"]
        p[text] = p.get(text, 0) + 1

    def _call(self, name, method, *args):
        """Deliver one message to a bot. Returns (reply, seconds). A crash removes the bot."""
        start = time.perf_counter()
        try:
            reply = getattr(self.seats[name], method)(*args)
        except Exception as error:           # the live client would die and drop its socket
            self.stats[name]["crashed"] = True
            self._problem(name, f"crash: {error!r}"[:200])
            self.connected.remove(name)
            self.engine.remove_player(name)
            return None, time.perf_counter() - start
        return reply, time.perf_counter() - start

    def broadcast(self):
        """broadcast_state(): every connected bot gets its own snapshot.

        Returns the reply of the player whose turn it is: (action dict or None, seconds)."""
        while True:                          # server.py repeats the broadcast after a removal
            controls = self.controls()
            turn = self.engine.current_turn
            found, spent, removed = None, 0.0, False
            for name in list(self.connected):
                payload = self.engine.snapshot(name)
                payload.update(controls)
                reply, secs = self._call(name, "on_state", json.loads(json.dumps(payload)))
                if name not in self.connected:
                    removed = True
                elif name == turn:
                    found, spent = reply, secs
                elif reply is not None:
                    self._problem(name, "action out of turn")
            if not removed:
                return found, spent

    def _apply_timeout(self, name):
        e = self.engine
        player = e.players[name]
        action = "check" if player.bet == e.current_bet else "fold"
        before = self._before(name)
        result = e.place_action(name, action)
        if not result["ok"]:
            raise RuntimeError(f"server timeout action rejected: {result['error']}")
        e.last_action["timeout"] = {"player": name, "action": action}
        self._record_action(before, name, action, timeout=True)

    def _before(self, name):
        """What the action will cost, read before it is applied. (After it, last_action may
        already be the payout: the engine reports only the latest event.)"""
        e, p = self.engine, self.engine.players[name]
        return e.phase, p.bet, p.stack, e.current_bet

    def _record_action(self, before, name, action, target=0, timeout=False, fallback=False):
        phase, bet, stack, current = before
        if action == "call":
            entry = [STREET[phase], name, "call", min(current - bet, stack)]
        elif action in ("raise", "bet"):
            entry = [STREET[phase], name, "raise", target - bet, target]
        else:
            entry = [STREET[phase], name, action, 0]
        if timeout:
            entry.append("timeout")
        if fallback:
            entry.append("after-reject")
        self.hand["actions"].append(entry)

    def turn(self, reply, secs):
        """The acting player's reply to the broadcast that announced its turn."""
        e = self.engine
        name = e.current_turn
        st = self.stats[name]
        st["decisions"] += 1
        st["ms_total"] += secs * 1000
        st["ms_max"] = max(st["ms_max"], secs * 1000)
        if reply is None or secs > self.timeout:
            st["timeouts" if reply is not None else "no_response"] += 1
            self._apply_timeout(name)
            return self.broadcast()
        before = self._before(name)
        result = e.place_action(name, reply.get("action"), reply.get("amount", 0))
        if result["ok"]:
            self._record_action(before, name, reply["action"], reply.get("amount", 0))
            self._call(name, "on_result", True)
            return self.broadcast()
        st["illegal"] += 1
        self._problem(name, f"rejected {reply}: {result['error']}"[:200])
        follow, s1 = self._call(name, "on_result", False)
        again, s2 = self.broadcast()            # the server re-broadcasts the unchanged state
        follow = follow if follow is not None else again
        if follow is None or s1 + s2 > self.timeout:
            st["no_response"] += 1
            self._apply_timeout(name)
            return self.broadcast()
        before = self._before(name)
        result = e.place_action(name, follow.get("action"), follow.get("amount", 0))
        if not result["ok"]:
            st["illegal"] += 1
            self._problem(name, f"rejected follow-up {follow}: {result['error']}"[:200])
            self._apply_timeout(name)
            return self.broadcast()
        st["fallback_after_reject"] += 1
        self._record_action(before, name, follow["action"], follow.get("amount", 0), fallback=True)
        self._call(name, "on_result", True)
        return self.broadcast()

    # ------------------------------------------------------------------ the game
    def _start_hand_record(self, stacks_before):
        e = self.engine
        self.hand = {"n": e.hand_number, "button": e.dealer, "sb": e.small_blind_player,
                     "bb": e.big_blind_player, "start": stacks_before,
                     "hole": {pid: "".join(card(c) for c in p.hole_cards)
                              for pid, p in e.players.items() if p.hole_cards},
                     "actions": []}

    def _end_hand_record(self, contested):
        e = self.engine
        a = e.last_action or {}
        self.hand["board"] = "".join(card(c) for c in e.community_cards)
        self.hand["showdown"] = contested
        self.hand["pot"] = a.get("pot")
        self.hand["won"] = a.get("payouts") or ({a["winners"][0]: a.get("pot")} if a.get("winners") else {})
        self.hand["end"] = {pid: p.stack for pid, p in e.players.items()}
        self.hands.append(self.hand)
        self.hand = None

    def play(self):
        e = self.engine
        t0 = time.perf_counter()
        for name in self.order:                      # bots join one by one
            e.add_player(name, NAMES.get(name, name))
            self.connected.append(name)
            self.broadcast()
        self.running = True                          # instructor presses Start
        if e.can_start_hand():
            e.match_started = True
        while self.running and e.can_start_hand():
            before = {pid: p.stack for pid, p in e.players.items()}
            e.start_hand()
            self._start_hand_record(before)
            reply, secs = self.broadcast()
            guard = 0
            while e.phase not in ("WAITING", "SHOWDOWN"):
                guard += 1
                if guard > 500:
                    raise RuntimeError("hand did not finish")
                reply, secs = self.turn(reply, secs)
            contested = e.phase == "SHOWDOWN"
            if contested:
                e.finalize_showdown()
            self._end_hand_record(contested)
            if contested:
                self.broadcast()
        return self.result(time.perf_counter() - t0)

    def result(self, seconds):
        e = self.engine
        final = {name: (e.players[name].stack if name in e.players else 0) for name in self.order}
        best = max(final.values())
        winners = [n for n, s in final.items() if s == best]
        ordered = sorted(final.values(), reverse=True)
        place = {}
        for n, s in final.items():
            first, last = ordered.index(s), len(ordered) - 1 - ordered[::-1].index(s)
            place[n] = (first + last) / 2 + 1
        for name, seat in self.seats.items():
            st = self.stats[name]
            st["ms_total"] = round(st["ms_total"], 1)
            st["ms_max"] = round(st["ms_max"], 1)
            if name == "apex":
                st["apex_internal_errors"] = seat.bot.internal_errors
                st["apex_late"] = seat.late
            if not st["problems"]:
                del st["problems"]
        return {"order": self.order, "deck_seed": self.deck_seed, "hands_played": e.hands_completed,
                "final": final, "winners": winners, "place": place,
                "busted": [n for n, s in final.items() if s == 0],
                "seconds": round(seconds, 2), "stats": self.stats, "hands": self.hands}


def play_game(order, deck_seed, bot_seeds=None):
    bot_seeds = bot_seeds or {"apex": deck_seed * 7 + 1, "texas": deck_seed * 7 + 2, "challenger": 4444}
    return Game(order, deck_seed, bot_seeds).play()
