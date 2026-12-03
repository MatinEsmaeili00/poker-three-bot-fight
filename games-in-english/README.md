# Games told in plain English

These are real-server games (the real server program and each bot's own program) from `live-1k`, chosen because each one shows something typical or important about how the bots play. Each page starts with a short summary of the game, then tells every hand: who was dealer, everyone's cards (in a real game nobody sees the others' cards; we show them so you can follow), every bet, the shared cards, and who won.

Cards are written as rank and suit: A♠ is the ace of spades, 10♥ the ten of hearts, K♦ the king of diamonds, Q♣ the queen of clubs. Poker words are explained in the [glossary](../HOW_THEY_PLAY.md#glossary).

Want a different game? Run `.venv/bin/python -m harness.story results/live-1k NUMBER` (any game number from 0 to 516).

## [The challenger gets ahead, then freezes](game-00140.md)

The challenger's typical win: it builds a lead, and once nobody can catch it, it only checks and folds.

**The challenger wins this game** after 100 hands. Final chips: the challenger 1,632 · Apex 1,368 · texas-bot 0.

- texas-bot was knocked out in hand 8 by the challenger.
- Who had the most chips after each hand: texas-bot (hands 1–2), then the challenger (hands 3–100).
- From hand 80 on, the challenger's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 20 moves, 20 of them checks or folds.
- Biggest pots: hand 8, 1,862 chips to the challenger; hand 27, 530 chips to the challenger; hand 4, 242 chips to the challenger.

## [Apex knocks both opponents out](game-00371.md)

Apex's typical win: it takes big pots and ends the game early with every chip.

**Apex wins this game** after 52 hands. Final chips: Apex 3,000 · the challenger 0 · texas-bot 0.

- The challenger was knocked out in hand 14 by Apex. texas-bot was knocked out in hand 52 by Apex.
- Who had the most chips after each hand: Apex (hands 1–52).
- Biggest pots: hand 14, 1,892 chips to Apex; hand 52, 1,544 chips to Apex; hand 44, 1,200 chips to Apex.

## [Apex had a safe lead and still lost](game-00426.md)

Apex reached a lead nobody could catch, kept playing big pots, and lost the game. This is the weak spot the challenger's 'freeze when safe' rule avoids.

**The challenger wins this game** after 75 hands. Final chips: the challenger 3,000 · Apex 0 · texas-bot 0.

- texas-bot was knocked out in hand 27 by Apex. Apex was knocked out in hand 75 by the challenger.
- Who had the most chips after each hand: the challenger (hands 1–12), then texas-bot (hand 13), then Apex (hands 14–71), then the challenger (hands 72–75).
- From hand 52 on, Apex's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 48 moves, 21 of them checks or folds.
- Biggest pots: hand 75, 2,464 chips to the challenger; hand 51, 2,160 chips to Apex; hand 14, 1,650 chips to Apex.

## [A texas-bot win](game-00486.md)

texas-bot wins: it hits strong hands and gets paid by callers.

**texas-bot wins this game** after 93 hands. Final chips: texas-bot 3,000 · Apex 0 · the challenger 0.

- The challenger was knocked out in hand 34 by texas-bot. Apex was knocked out in hand 93 by texas-bot.
- Who had the most chips after each hand: the challenger (hands 1–2), then texas-bot (hand 3), then the challenger (hands 4–30), then texas-bot (hands 31–50), then Apex (hand 51), then texas-bot (hand 52), then Apex (hands 53–60), then texas-bot (hands 61–66), then Apex (hands 67–70), then texas-bot (hands 71–93).
- From hand 81 on, texas-bot's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 29 moves, 15 of them checks or folds.
- Biggest pots: hand 93, 2,454 chips to texas-bot; hand 31, 1,720 chips to texas-bot; hand 71, 1,000 chips to texas-bot.

## [The closest finish](game-00033.md)

A game that went all 100 hands and was decided by a handful of chips.

**The challenger wins this game** after 100 hands. Final chips: the challenger 1,501 · Apex 1,499 · texas-bot 0.

- texas-bot was knocked out in hand 56 by Apex.
- Who had the most chips after each hand: the challenger (hand 1), then Apex (hand 2), then the challenger (hands 3–100).
- Biggest pots: hand 49, 968 chips to Apex; hand 56, 650 chips to Apex; hand 53, 610 chips to texas-bot and Apex.

## [The biggest pot](game-00416.md)

The game with the single biggest pot.

**The challenger wins this game** after 91 hands. Final chips: the challenger 3,000 · texas-bot 0 · Apex 0.

- texas-bot was knocked out in hand 33 by Apex. Apex was knocked out in hand 91 by the challenger.
- Who had the most chips after each hand: the challenger (hand 1), then texas-bot (hands 2–3), then the challenger (hands 4–6), then texas-bot (hands 7–14), then the challenger (hand 15), then Apex (hands 16–24), then texas-bot (hands 25–26), then Apex (hands 27–81), then the challenger (hands 82–91).
- Biggest pots: hand 83, 2,996 chips to Apex and the challenger; hand 91, 2,816 chips to the challenger; hand 33, 2,315 chips to Apex.
