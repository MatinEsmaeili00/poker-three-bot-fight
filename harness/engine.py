"""The OFFICIAL engine, imported unchanged from vendor/ai-poker-server.

SeededEngine only replaces where the deck shuffle gets its randomness: the official
`_build_deck` calls the global `random.shuffle`; here the same 52-card list, built the
same way, is shuffled by a private `random.Random(seed)`. The live launcher
(harness/live/serve.py) gives the real server the same private generator, so a seed
deals the same cards online and offline. Every rule is inherited unchanged.
"""

from .paths import add_to_path

add_to_path()

from app.config import load_config  # noqa: E402  (official code, unchanged)
from app.engine import Card, PokerEngine, Suit  # noqa: E402

SETTINGS = load_config()          # the server's own config.toml: 1000 chips, 10/20, 100 hands, 5 s


class SeededEngine(PokerEngine):
    def __init__(self, deck_rng, **kwargs):
        super().__init__(**kwargs)
        self.deck_rng = deck_rng

    def _build_deck(self):
        deck = [Card(rank, suit) for suit in Suit for rank in range(2, 15)]
        self.deck_rng.shuffle(deck)
        return deck


def new_engine(deck_rng):
    s = SETTINGS
    return SeededEngine(deck_rng, starting_stack=s.starting_stack, small_blind=s.small_blind,
                        big_blind=s.big_blind, max_hands=s.max_hands, max_players=s.max_players)
