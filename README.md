# Three-bot fight: Apex vs texas-bot vs the challenger

Three poker bots from the CSC 4444 class play each other on the official tournament server,
over and over, and every game is recorded. This page explains what was done and what came out,
in plain English.

| Bot | Who made it | Code used (unchanged) |
|---|---|---|
| **Apex** | Matin ([poker-tournament-ai](https://github.com/MatinEsmaeili00/poker-tournament-ai)) | commit `125b4d2` |
| **texas-bot** | [longseason/texas-bot](https://github.com/longseason/texas-bot) | commit `fd2a2ea` |
| **The challenger** | Gavin ([csc4444-poker-challenger](https://github.com/GavinCouch/csc4444-poker-challenger)) | commit `cacf871` |
| The server | [binaya07/ai-poker-server](https://github.com/binaya07/ai-poker-server) | commit `0382d60`, its newest |

None of these repositories was changed. This repository only downloads them and runs them.

## Start here

| Page | What it tells you |
|---|---|
| **[How the three bots play](HOW_THEY_PLAY.md)** | Each bot's idea, how it makes a decision, its habits, strengths and weak spots, and how they match up. Plus a glossary of poker words. |
| **[Games told in plain English](games-in-english/README.md)** | Real games from the real server, hand by hand: everyone's cards, every bet, who won each pot and why. |
| [Results: 10,002 games offline](results/offline-10k/summary.md) | The big run: win rates to within 1 point, chips, head to head, how each bot plays. |
| [Results: 1,002 games on the real server](results/live-1k/summary.md) | Win rates, chips, and how each bot plays, with a plain-English summary on top. |
| [Results: 1,002 games offline](results/offline-1k/summary.md) | The same deals offline. [Side by side with the real server](results/live-vs-offline-1k.md). |
| [Online and offline give the same games](results/verify/README.md) | The check that the fast offline version plays exactly like the real server. |

## What we found (10,002 games offline, 1,002 on the real server)

| Bot | Games won, 10,002 offline | Games won, 1,002 real server | Chips per game (10,002) |
|---|---|---|---|
| **The challenger** | **47.0%** ± 0.9 | **48.5%** ± 3.1 | −56 |
| Apex | 33.5% ± 0.9 | 31.9% ± 2.9 | **+142** |
| texas-bot | 19.6% ± 0.8 | 19.6% ± 2.3 | −86 |

**The challenger wins the most games, Apex is second, and texas-bot third,** in every run: offline
and on the real server, after 1,000 games and after 10,000. A bot no better than the others would
win 1 game in 3. These differences are far bigger than luck (the ± is the 95% uncertainty range).

**But Apex wins the most chips:** +142 per game. It takes about 148 per game from texas-bot and is
about even with the challenger, while the challenger and texas-bot both lose chips on average. This
sounds like a contradiction, but only first place counts:

- **The challenger gets ahead by the middle of the game, then freezes.** Once it has more chips
  than the other two combined, plus every blind still to come, nobody can catch it, and from then on
  it only checks or folds. It reached such a lead in 4,158 of the 10,002 games and lost none of them.
- **Apex earns its chips in big pots,** often by knocking texas-bot out. It wins 40% of the games
  that end early (texas-bot wins 46% of those). But it falls behind in the middle of many games, and
  it keeps playing even when it is safely ahead: it lost 92 games after reaching a lead that could
  not be caught.
- **Apex loses the heads-up endings against the challenger.** In a third of games texas-bot is
  knocked out first, and in the heads-up that follows, the challenger wins 79%. Even when Apex starts
  it with more chips, Apex wins only 43%. Against texas-bot heads-up, Apex wins 71% and keeps 91% of
  its leads. This is the biggest thing standing between Apex and more wins.
- **texas-bot is easy to read.** It only bets with a real hand and calls bets very often, so Apex
  can fold cheaply when texas-bot bets and keep betting when it checks.

None of the three bots ever made an illegal move, ran out of time, or crashed: about 3.3 million
decisions offline and 330,935 on the real server.

## Is the fast offline version the same as the real server?

**Yes.** We checked it three ways ([details](results/verify/README.md)):

1. **Same code.** The offline version uses the server's own rules file, unchanged. It is identical,
   byte for byte, to the newest version of the server on GitHub (`0382d60`; the rules last changed on
   2026-11-30), so it is not out of date.
2. **Same games.** We played 300 games with test bots that always make the same choice in the same
   spot. Each game ran once on the real server and once offline, with the same cards. All 300 came
   out identical: every card, bet, pot and chip count over 6,325 hands. The test bots deliberately
   triggered the tricky cases too: all-ins, side pots, refused moves, and running out of time.
3. **Same results with the real bots.** The 1,002 games were also played on the real server, with
   each bot's own program and the same cards. Every one of them replays exactly on the offline rules
   (87,074 hands). The win rates agree within chance: 48.5% vs 48.5%, 31.9% vs 34.4%, and 19.6% vs
   17.1%. How each bot plays matches to within about a point.

Other offline simulators: Apex's own and the challenger's own also use the current server version.
texas-bot's own simulator is a separate rewrite of the rules, not the official server, so the
numbers in texas-bot's README come from a slightly different game.

## Where things are (status)

| Stage | State |
|---|---|
| 1. Download the four projects at their newest versions, build everything | done |
| 2. Check the offline version is the current server code | done: identical |
| 3. Offline game runner, each bot playing exactly as its own program does | done |
| 4. Live setup: the real server program and each bot's real program | done |
| 5. Online and offline give the same games | done: 300 of 300 identical |
| 6. 1,000 games | **done**: 1,002 on the real server (0 failures) and 1,002 offline, same cards |
| 7. 10,000 games | **done**: 10,002 offline (verified identical to the real server) |
| 8. Plain-English pages | **done**: [how they play](HOW_THEY_PLAY.md) (10,002 games) and [game stories](games-in-english/README.md) (real server) |

## What is recorded, and how to read it

Every game is saved with every hand: everyone's cards, the dealer and blinds, every bet with its
size, the shared cards, who won each pot, and everyone's chips after each hand. Live games also keep
the server's own log of every move it received, including refused ones, and a copy of what the
table looked like to an observer.

The saved files (`.json`, `.jsonl.gz`) are for computer programs. They are compressed and not meant
to be read directly. To read a game as a person, use the plain-English versions:

- [games-in-english/](games-in-english/README.md): selected games already written out as stories.
- Any game as a story: `.venv/bin/python -m harness.story results/live-1k 17` (game 17 of the live run).
- Any game as a short hand list: `.venv/bin/python -m harness.show results/live-1k 17`.

| Folder | What is in it |
|---|---|
| `results/offline-1k/`, `results/offline-10k/` | Offline games: `summary.md` (read this), `habits.json`, and the games (`games-*.jsonl.gz`) |
| `results/live-1k/` | Games on the real server: the same, plus `raw/` (the server's own log, the observer's view, and each bot program's output) |
| `results/verify/` | The online-vs-offline check |
| `harness/` | The code that runs everything (described below) |

## How it was done

- **Offline (fast).** A program deals the cards with the server's own rules code and passes each bot
  exactly the messages the server would send. Each bot answers through its own code, the way its own
  connection program does. About 1 second per game.
- **Live (real).** For each game we start the real server program and each bot's own program (with
  the command from its README), seat them in the planned order, and press Start as the instructor.
  The match plays out with the server's real timing (half a second between hands, 5 seconds to act).
  16 tables run at once, about 16 games per minute.
- **Fair seating.** Every card deal is played 6 times, once for each way of seating the three bots,
  so every bot gets every seat with the same cards.
- **Fresh bots every game.** No bot remembers anything from earlier games. Apex can remember
  opponents between matches in a real tournament, but here every game starts from zero for all three.
- **Same cards online and offline.** The live server gets a fixed seed for its card shuffle (the only
  random thing in it), so a game can be replayed exactly offline.

## Run it yourself

Needs Linux or macOS, Python 3.11+, Rust (for Apex) and a C compiler (for the challenger).

```bash
./setup.sh                                            # download the 4 projects, build, check the engine
.venv/bin/python -m pytest -q tests                   # checks of this harness
.venv/bin/python -m harness.run_offline --games 1002 --out results/offline-1k --seed-base 1
.venv/bin/python -m harness.live.run_live --games 1002 --tables 16 --out results/live-1k --seed-base 1
.venv/bin/python -m harness.verify replay results/live-1k        # live games replay on the offline rules
.venv/bin/python -m harness.compare results/live-1k results/offline-1k
.venv/bin/python -m harness.habits results/offline-1k            # the habit numbers in HOW_THEY_PLAY.md
.venv/bin/python -m harness.story results/live-1k 17             # a game in plain English
```

| Program | What it does |
|---|---|
| `harness/engine.py` | Loads the server's own rules code; seeds the card shuffle |
| `harness/bots.py` | Seats each bot, doing exactly what its own connection program does |
| `harness/arena.py` | Plays one game offline, step by step like the server |
| `harness/run_offline.py` | Plays many offline games in parallel and saves them |
| `harness/live/` | Runs the real server and the real bot programs; the scripted test bots |
| `harness/verify.py`, `harness/compare.py` | The online-vs-offline checks |
| `harness/analyze.py`, `harness/habits.py` | Win rates, chips, habits |
| `harness/story.py`, `harness/show.py` | Games as plain English |
