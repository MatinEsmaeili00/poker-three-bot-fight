"""Offline seats for the three bots.

Each seat does what that bot's own WebSocket client does with the server's messages, calling
the bot's code unchanged:

    on_state(payload)  -> a `state` message arrived; returns the action the client would send
                          ({"action": ..., "amount": ...}) or None
    on_result(ok)      -> the `action_result` for our last action; may return the action the
                          client sends after a rejection

Live clients mirrored here:
    Apex        apex/client.py        Client._handle / _on_state / _send_safe
    texas-bot   holdem_bot/client.py  run_bot loop + Bot.on_state / on_rejected
    challenger  bot/__main__.py       play()

Seeds: the live programs seed their own random generators (challenger: --seed 4444 by default;
Apex and texas-bot: from the OS). Offline, Apex and texas-bot get a seed derived from the game,
and the challenger keeps 4444, so a game can be replayed.
"""

import time

from .paths import add_to_path

add_to_path()

BOTS = ("apex", "texas", "challenger")


class Seat:
    name = "base"

    def __init__(self, player_id, seed):
        self.player_id = player_id
        self.seed = seed

    def on_state(self, payload):
        raise NotImplementedError

    def on_result(self, ok):
        return None


class ApexSeat(Seat):
    """apex/client.py, with the tournament configuration it plays with (models/final_config.json)."""
    name = "apex"
    budget_s = 3.0                       # the client's --budget default

    def __init__(self, player_id, seed):
        super().__init__(player_id, seed)
        from apex.bot import ApexBot
        from apex.final import load_final_config
        # Fresh opponent models: the live client loads them from --models, which is a new
        # empty path for every live game (no memory between games, as offline).
        self.bot = ApexBot(player_id, config=load_final_config(None), seed=seed, models={})
        self.last_turn = None
        self.pending = False
        self.last_payload = None
        self.late = 0

    def on_state(self, payload):
        from apex.bot import safe_action
        from apex.client import turn_signature
        from apex.state import read_table
        self.last_payload = payload
        try:
            table = self.bot.observe(payload)
        except Exception:
            table = read_table(payload)
        if table.hand_number == 0:
            self.last_turn, self.pending = None, False
        if table.current_turn != self.player_id:
            self.pending = False
            return None
        sig = turn_signature(payload)
        if self.pending or sig == self.last_turn:
            return None
        self.last_turn = sig
        start = time.perf_counter()
        try:
            action, amount = self.bot.choose(table)
        except Exception:
            action, amount = safe_action(table, self.player_id)
        if time.perf_counter() - start > self.budget_s:      # the client sends a safe action instead
            self.late += 1
            action, amount = safe_action(table, self.player_id)
        self.pending = True
        self.bot.commit(table, action, amount)
        return {"action": action, "amount": int(amount)} if action == "raise" else {"action": action}

    def on_result(self, ok):
        from apex.bot import safe_action
        self.pending = False
        if ok:
            return None
        table = self.bot.observe(self.last_payload)          # Client._send_safe
        if table.current_turn != self.player_id:
            return None
        action, amount = safe_action(table, self.player_id)
        self.bot.commit(table, action, amount)
        self.pending = True
        return {"action": action}


class TexasSeat(Seat):
    """holdem_bot/client.py run_bot(): every state goes through Bot.on_state."""
    name = "texas"

    def __init__(self, player_id, seed):
        super().__init__(player_id, seed)
        from holdem_bot.client import Bot
        from holdem_bot.strategy import Config
        self.bot = Bot(player_id, config=Config(seed=seed), verbose=False)
        self.last_state = None

    @staticmethod
    def _message(decision):
        from holdem_bot.client import action_message
        msg = action_message(decision)
        msg.pop("type")
        return msg

    def on_state(self, payload):
        self.last_state = payload
        d = self.bot.on_state(payload)
        return None if d is None else self._message(d)

    def on_result(self, ok):
        if ok:
            return None
        d = self.bot.on_rejected(self.last_state)
        if d is not None and self.last_state.get("current_turn") == self.player_id:
            return self._message(d)
        return None


class ChallengerSeat(Seat):
    """bot/__main__.py play() with the default --policy tournament and --seed 4444."""
    name = "challenger"

    def __init__(self, player_id, seed=None):
        super().__init__(player_id, seed)
        from bot.tournament import TournamentBot
        self.bot = TournamentBot(player_id, seed=4444)
        self.sent = None
        self.pending = False
        self.retry = False

    def on_state(self, state):
        from bot.strategy import safe_action, turn_key
        self.bot.observe(state)
        if state["hand_number"] == 0:
            self.sent, self.pending, self.retry = None, False, False
        if state["current_turn"] != self.player_id or state.get("paused") or self.pending:
            return None
        key = turn_key(state)
        if self.sent == (key, "fallback") or (self.sent == (key, "normal") and not self.retry):
            return None
        use_fallback = self.retry and self.sent == (key, "normal")
        self.retry = False
        if use_fallback:
            action = safe_action(state, self.player_id)
        else:
            try:
                action = self.bot.decide(state)
            except (ValueError, KeyError, IndexError, ArithmeticError):
                action = safe_action(state, self.player_id)
                use_fallback = True
        self.sent, self.pending = (key, "fallback" if use_fallback else "normal"), True
        return dict(action)

    def on_result(self, ok):
        self.pending = False
        if not ok:
            self.retry = True            # acts on the state the server re-broadcasts
        return None


SEATS = {"apex": ApexSeat, "texas": TexasSeat, "challenger": ChallengerSeat}


def make_seat(name, player_id, seed):
    if name not in SEATS:                         # s1, s2, s3: deterministic test bots
        from .live.scripted import ScriptedSeat
        return ScriptedSeat(player_id, seed)
    return SEATS[name](player_id, seed)
