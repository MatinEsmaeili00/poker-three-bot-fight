"""Checks of the harness itself: python -m pytest -q tests"""

import pytest

from harness.arena import play_game
from harness.verify import compare_games, replay


@pytest.fixture(scope="module")
def real_games():
    return [play_game(order, seed) for order, seed in (
        (("apex", "texas", "challenger"), 11), (("challenger", "texas", "apex"), 12), (("texas", "apex", "challenger"), 13))]


def test_chips_are_conserved_every_hand(real_games):
    for g in real_games:
        for h in g["hands"]:
            assert sum(h["start"].values()) == 3000
            assert sum(h["end"].values()) == 3000
            assert sum(h["won"].values()) == h["pot"]


def test_every_record_replays_exactly_on_the_engine(real_games):
    for g in real_games:
        assert replay(g) == []


def test_no_rule_problems(real_games):
    for g in real_games:
        for name, st in g["stats"].items():
            assert st["illegal"] == st["timeouts"] == st["no_response"] == 0
            assert not st["crashed"]


def test_scripted_games_are_deterministic():
    flags = set()
    for seed in range(40, 46):
        a = play_game(("s7", "s8", "s9"), seed)
        b = play_game(("s7", "s8", "s9"), seed)
        assert compare_games(a, b) == []
        flags |= {x for h in a["hands"] for act in h["actions"] for x in act if isinstance(x, str)}
    assert {"after-reject", "timeout"} <= flags              # the edge cases are exercised


def test_seating_follows_join_order():
    g = play_game(("challenger", "apex", "texas"), 5)
    assert g["order"] == ["challenger", "apex", "texas"]
    assert g["hands"][0]["button"] == "challenger"          # the first seat has the first button
