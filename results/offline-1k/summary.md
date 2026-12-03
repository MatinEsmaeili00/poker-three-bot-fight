# Offline arena: 1,002 games

1,002 games (167 different card deals, each played 6 times so every bot sits in every seat with the same cards). 3 players, 1,000 chips each, blinds 10/20, up to 100 hands; most chips at the end wins.

## What this means

**The challenger won the most games: 486 of 1,002 (48.5%).** Apex won 34.4% and texas-bot 17.1%. With three players, a bot that is no better than the others would win about 1 game in 3 (33.3%). The ranking is clear: the uncertainty ranges (±) of the three bots do not overlap, so it is not luck. In chips, Apex did best (+191 chips per game on average) and texas-bot worst (-168). Winning chips and winning games are not the same thing: only first place counts, so a bot can win many games with a small, protected lead and lose chips in the games it loses. 72% of games went the full 100 hands; the rest ended early because one bot won every chip.

How each bot plays, in plain English: [HOW_THEY_PLAY.md](../../HOW_THEY_PLAY.md).

## The numbers

| Bot | Win rate (95% CI) | Wins | Net chips / game (95% CI) | Busted | Mean place |
|---|---|---|---|---|---|
| **challenger** | **48.5%** ± 3.2 | 486 | -23 ± 58 | 43.1% | 1.84 |
| **Apex** | **34.4%** ± 3.0 | 345 | +191 ± 69 | 35.1% | 1.94 |
| **texas-bot** | **17.1%** ± 2.4 | 171 | -168 ± 61 | 46.5% | 2.23 |

*How to read this: "Win rate" is the share of games the bot finished with the most chips. "± 3.2" means we are 95% sure the true rate is within 3.2 points of the number shown. "Net chips" is the average gain or loss per game (each bot starts with 1,000). "Busted" is how often it lost all its chips. "Mean place" is 1 for first, 3 for last.*

Head to head (share of games finishing with more chips than the other):

| Pair | First ahead |
|---|---|
| Apex vs texas-bot | Apex 64.7%, texas-bot 35.3% |
| Apex vs challenger | Apex 41.6%, challenger 58.4% |
| challenger vs texas-bot | challenger 57.8%, texas-bot 42.2% |

Chip flow (net chips per game one bot took from the other, summed over all hands):

| Pair | Net chips per game |
|---|---|
| Apex vs texas-bot | Apex +173 from texas-bot |
| Apex vs challenger | Apex +18 from challenger |
| challenger vs texas-bot | texas-bot +5 from challenger |

Games: 87.3 hands on average; 28.5% ended early with one bot holding every chip; 71.9% went the full 100 hands.

Win rate by seat (seat 1 joins first and has the first button):

| Bot | Seat 1 | Seat 2 | Seat 3 | Busted first |
|---|---|---|---|---|
| challenger | 50.9% | 49.4% | 45.2% | 33.1% |
| Apex | 34.1% | 34.7% | 34.4% | 25.6% |
| texas-bot | 16.8% | 15.3% | 19.2% | 37.5% |

How they play (per hand dealt):

*VPIP = how often it puts chips in before the flop by choice. PFR = how often it raises before the flop. "Postflop raises per call" above 1 means it bets and raises more than it calls. "Showdowns" = how often the hand goes to the end and cards are shown.*

| Bot | VPIP | PFR | Postflop raises per call | Showdowns | Showdowns won | Chips / hand |
|---|---|---|---|---|---|---|
| challenger | 40.1% | 23.4% | 4.30 | 7.8% | 58.5% | -0.3 |
| Apex | 48.4% | 27.2% | 6.34 | 6.1% | 54.1% | +2.5 |
| texas-bot | 46.5% | 32.8% | 0.88 | 10.2% | 48.7% | -2.5 |

Rules and speed (the server allows 5 s per action):

*Illegal = moves the server refused. Timeouts = the bot was too slow and the server acted for it. Crashes = the bot program stopped. Zeros everywhere mean every bot followed the rules.*

| Bot | Decisions | Mean ms | Max ms | Illegal | Timeouts | No answer | Crashes |
|---|---|---|---|---|---|---|---|
| challenger | 105,489 | 0.5 | 18 | 0 | 0 | 0 | 0 |
| Apex | 111,856 | 12.9 | 68 | 0 | 0 | 0 | 0 |
| texas-bot | 114,672 | 51.7 | 361 | 0 | 0 | 0 | 0 |
