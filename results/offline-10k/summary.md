# Offline arena: 10,002 games

10,002 games (1,667 different card deals, each played 6 times so every bot sits in every seat with the same cards). 3 players, 1,000 chips each, blinds 10/20, up to 100 hands; most chips at the end wins.

## What this means

**The challenger won the most games: 4697 of 10,002 (47.0%).** Apex won 33.5% and texas-bot 19.6%. With three players, a bot that is no better than the others would win about 1 game in 3 (33.3%). The ranking is clear: the uncertainty ranges (±) of the three bots do not overlap, so it is not luck. In chips, Apex did best (+142 chips per game on average) and texas-bot worst (-86). Winning chips and winning games are not the same thing: only first place counts, so a bot can win many games with a small, protected lead and lose chips in the games it loses. 73% of games went the full 100 hands; the rest ended early because one bot won every chip.

How each bot plays, in plain English: [HOW_THEY_PLAY.md](../../HOW_THEY_PLAY.md).

## The numbers

| Bot | Win rate (95% CI) | Wins | Net chips / game (95% CI) | Busted | Mean place |
|---|---|---|---|---|---|
| **challenger** | **47.0%** ± 0.9 | 4697 | -56 ± 17 | 44.4% | 1.87 |
| **Apex** | **33.5%** ± 0.9 | 3346 | +142 ± 21 | 37.2% | 1.97 |
| **texas-bot** | **19.6%** ± 0.8 | 1959 | -86 ± 19 | 41.9% | 2.17 |

*How to read this: "Win rate" is the share of games the bot finished with the most chips. "± 0.9" means we are 95% sure the true rate is within 0.9 points of the number shown. "Net chips" is the average gain or loss per game (each bot starts with 1,000). "Busted" is how often it lost all its chips. "Mean place" is 1 for first, 3 for last.*

Head to head (share of games finishing with more chips than the other):

| Pair | First ahead |
|---|---|
| Apex vs texas-bot | Apex 61.1%, texas-bot 38.9% |
| Apex vs challenger | Apex 42.2%, challenger 57.8% |
| challenger vs texas-bot | challenger 55.7%, texas-bot 44.3% |

Chip flow (net chips per game one bot took from the other, summed over all hands):

| Pair | Net chips per game |
|---|---|
| Apex vs texas-bot | Apex +148 from texas-bot |
| Apex vs challenger | challenger +6 from Apex |
| challenger vs texas-bot | texas-bot +62 from challenger |

Games: 87.9 hands on average; 27.8% ended early with one bot holding every chip; 72.8% went the full 100 hands.

Win rate by seat (seat 1 joins first and has the first button):

| Bot | Seat 1 | Seat 2 | Seat 3 | Busted first |
|---|---|---|---|---|
| challenger | 46.7% | 47.0% | 47.2% | 35.2% |
| Apex | 31.9% | 34.0% | 34.5% | 26.5% |
| texas-bot | 19.3% | 19.3% | 20.2% | 34.0% |

How they play (per hand dealt):

*VPIP = how often it puts chips in before the flop by choice. PFR = how often it raises before the flop. "Postflop raises per call" above 1 means it bets and raises more than it calls. "Showdowns" = how often the hand goes to the end and cards are shown.*

| Bot | VPIP | PFR | Postflop raises per call | Showdowns | Showdowns won | Chips / hand |
|---|---|---|---|---|---|---|
| challenger | 40.0% | 23.6% | 4.20 | 8.1% | 58.1% | -0.8 |
| Apex | 48.6% | 27.3% | 6.61 | 6.4% | 53.0% | +1.8 |
| texas-bot | 46.4% | 32.6% | 0.88 | 10.3% | 50.2% | -1.2 |

Rules and speed (the server allows 5 s per action):

*Illegal = moves the server refused. Timeouts = the bot was too slow and the server acted for it. Crashes = the bot program stopped. Zeros everywhere mean every bot followed the rules.*

| Bot | Decisions | Mean ms | Max ms | Illegal | Timeouts | No answer | Crashes |
|---|---|---|---|---|---|---|---|
| challenger | 1,047,586 | 0.4 | 32 | 0 | 0 | 0 | 0 |
| Apex | 1,124,802 | 12.2 | 105 | 0 | 0 | 0 | 0 |
| texas-bot | 1,174,893 | 48.6 | 448 | 0 | 0 | 0 | 0 |
