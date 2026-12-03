"""Run the official server, unchanged, with a seeded deck and a flight recorder.

    python -m harness.live.serve --port 18101 --seed 7 --record game.jsonl

The server code is imported from vendor/ai-poker-server exactly as shipped and served by
uvicorn like its Dockerfile does (`uvicorn app.server:app`, default options). Two additions,
neither of which changes a rule or a timing:

1. Seeded deck. app/engine.py does `import random`; its only use is `random.shuffle(deck)` in
   `_build_deck`. Here the module's `random` name points to a private `random.Random(seed)`
   (the same Mersenne Twister as the global generator, with a known start). Hand k of a game
   gets the k-th shuffle, online and offline (harness/engine.py).

2. Flight recorder. Before app.server is imported, app.engine.PokerEngine is replaced by a
   subclass whose start_hand / place_action / finalize_showdown call the official method and
   then append one JSON line (time, hole cards, every action the server received with its
   result, payouts). It only reads the engine after each call.
"""

import argparse
import json
import random
import time

from ..paths import add_to_path

add_to_path()


def card(c):
    return str(c)


def recording_engine(base, path):
    out = open(path, "a", buffering=1)

    def write(event):
        event["t"] = round(time.time(), 4)
        out.write(json.dumps(event, separators=(",", ":")) + "\n")

    class RecordingEngine(base):
        def start_hand(self):
            stacks = {pid: p.stack for pid, p in self.players.items()}
            result = super().start_hand()
            write({"ev": "deal", "hand": self.hand_number, "match": self.match_number,
                   "order": list(self.player_order), "start": stacks, "button": self.dealer,
                   "sb": self.small_blind_player, "bb": self.big_blind_player,
                   "hole": {pid: "".join(card(c) for c in p.hole_cards) for pid, p in self.players.items() if p.hole_cards},
                   "turn": self.current_turn, "phase": self.phase})
            if self.phase in ("WAITING", "SHOWDOWN"):    # blinds put everyone all-in: hand over at once
                write({"ev": "act", "hand": self.hand_number, "player": None, "action": None, "ok": True,
                       "phase": self.phase, "turn": None, "board": "".join(card(c) for c in self.community_cards),
                       "last": self.last_action, "end": {pid: q.stack for pid, q in self.players.items()},
                       "complete": self.match_complete})
            return result

        def place_action(self, player_id, action, amount=0):
            p = self.players.get(player_id)
            before = [self.phase, p.bet, p.stack, self.current_bet] if p else None
            result = super().place_action(player_id, action, amount)
            event = {"ev": "act", "hand": self.hand_number, "player": player_id, "action": action,
                     "amount": amount, "ok": result["ok"], "before": before}
            if result["ok"]:
                event.update(phase=self.phase, turn=self.current_turn,
                             board="".join(card(c) for c in self.community_cards))
                if self.phase in ("WAITING", "SHOWDOWN"):
                    event["last"] = self.last_action
                    event["end"] = {pid: q.stack for pid, q in self.players.items()}
                    event["complete"] = self.match_complete
            else:
                event["error"] = result["error"]
            write(event)
            return result

        def finalize_showdown(self):
            pending = self.pending_payout is not None and self.phase == "SHOWDOWN"
            super().finalize_showdown()
            if pending:
                write({"ev": "payout", "hand": self.hand_number,
                       "end": {pid: q.stack for pid, q in self.players.items()},
                       "complete": self.match_complete})

        def remove_player(self, player_id):
            write({"ev": "leave", "hand": self.hand_number, "player": player_id, "phase": self.phase})
            super().remove_player(player_id)

    return RecordingEngine


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--record", required=True, help="flight recorder JSONL path")
    args = ap.parse_args(argv)
    import app.engine as engine_module           # official code, unchanged
    engine_module.random = random.Random(args.seed)
    engine_module.PokerEngine = recording_engine(engine_module.PokerEngine, args.record)
    import uvicorn
    from app.server import app                   # binds the recording subclass at import
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
