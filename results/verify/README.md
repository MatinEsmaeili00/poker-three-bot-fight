# Online vs offline: the same games

Question: does the offline arena (`harness/arena.py`, the official `app/engine.py` imported
unchanged) play exactly the game the real server plays?

## 1. Same code

`python -m harness.check_engine` ([`../engine_check.json`](../engine_check.json)):
`app/engine.py`, `app/server.py`, `app/config.py` and `config.toml` are byte-for-byte identical
to GitHub master (`0382d60`, the newest commit; the engine last changed on 2026-11-30).

## 2. Same games, action for action (deterministic test bots)

The three real bots use timed Monte Carlo and their own random seeds, so two runs of one deal can
differ. The scripted bots in `harness/live/scripted.py` decide from a hash of what they see, so the
same deal must give the same game. They exercise the server's edge cases on purpose: all-ins and
side pots, raises the server rejects (too small, checking into a bet) followed by a fallback, and
turns left unanswered so the server's 5 s timeout rule acts.

Each game was played **online** (real server process, each bot a separate WebSocket client, an
instructor pressing Start) and **offline** (the arena) with the same deck seed and seating, then
compared hand by hand: hole cards, button and blinds, every action (with timeout and
after-rejection flags), board, pot, payouts and every stack.

| Test set | Bots | Games | Identical | Hands | Actions | Timeouts | Rejected → fallback | All-in hands | Split / side pots |
|---|---|---|---|---|---|---|---|---|---|
| all-in heavy | s1 s2 s3 | 60 | **60** | 466 | 2,235 | 3 | 168 | 187 | 11 |
| calmer | s4 s5 s6 | 120 | **120** | 1,087 | 5,201 | 49 | 277 | 383 | 27 |
| price-aware (long games, 100-hand limit, heads-up endings) | s7 s8 s9 | 120 | **120** | 4,772 | 27,997 | 173 | 921 | 1,675 | 44 |
| **total** | | **300** | **300** | **6,325** | **35,433** | **225** | **1,366** | **2,245** | **82** |

Reports: `scripted-*-comparison.json`. Records: `scripted-*-live/`, `scripted-*-offline/`.
Reproduce: `python -m harness.live.run_live --games 120 --lineup s7,s8,s9 --seed-base 700 --out X`,
`python -m harness.run_offline --games 120 --lineup s7,s8,s9 --seed-base 700 --out Y`,
`python -m harness.verify same-games X Y`.

## 3. Real bots: 1,002 games on the real server

The three real bots played 1,002 games on the real server (each bot its own program, 16 tables at
once) with the same deals and seatings as the 1,002 offline games.

**Every live game replays exactly on the offline engine.** `python -m harness.verify replay results/live-1k`
replays each live game through the offline engine with the same deck seed: same hole cards, same
boards, every action the server accepted is accepted offline, same pots, same chips after every hand.
1,002 of 1,002 games, 87,074 hands, 330,935 actions ([`../live-1k/replay-check.json`](../live-1k/replay-check.json)).

**The bots saw every table state.** On a real server a very fast bot could act before a broadcast
reaches everyone, so others might miss a step. We checked 200 live games: the observer, who gets
each broadcast last, received all 87,053 table states the server produced. None were skipped.

**The results agree** ([`../live-vs-offline-1k.md`](../live-vs-offline-1k.md)). The bots choose
randomly (timed simulations, their own seeds), so single games differ, but the totals match within
chance:

| Bot | Win rate on the real server | Win rate offline | Difference (95% range) |
|---|---|---|---|
| The challenger | 48.5% | 48.5% | +0.0 ± 3.3 points |
| Apex | 31.9% | 34.4% | −2.5 ± 3.2 points |
| texas-bot | 19.6% | 17.1% | +2.5 ± 2.7 points |

How they play matches to within about a point: for example, VPIP 48.9% live vs 48.4% offline for
Apex, 46.8% vs 46.5% for texas-bot, 40.2% vs 40.1% for the challenger.

Rule problems on the real server: 0 illegal actions, 0 timeouts, 0 crashes, 0 failed games.

## How the live server is run

`harness/live/serve.py` imports the server unchanged and serves it with uvicorn like its Dockerfile.
Two additions that change no rule or timing: the deck shuffle uses a private `random.Random(seed)`
(the engine's only use of randomness), and a flight recorder subclass logs each `start_hand`,
`place_action` (accepted or rejected) and `finalize_showdown` after calling the official method.
