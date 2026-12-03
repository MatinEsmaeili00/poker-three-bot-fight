# Games told in plain English

These are real-server games (the real server program and each bot's own program) from `live-1k`, chosen because each one shows something typical or important about how the bots play. Each page starts with a short summary of the game, then tells every hand: who was dealer, everyone's cards (in a real game nobody sees the others' cards; we show them so you can follow), every bet, the shared cards, and who won.

Cards are written as rank and suit: A♠ is the ace of spades, 10♥ the ten of hearts, K♦ the king of diamonds, Q♣ the queen of clubs. Poker words are explained in the [glossary](../HOW_THEY_PLAY.md#glossary).

Want a different game? Run `.venv/bin/python -m harness.story results/live-1k NUMBER` (any game number from 0 to 1001).

## [The challenger gets ahead, then freezes](game-00615.md)

The challenger's typical win: it builds a lead, and once nobody can catch it, it only checks and folds.

**The challenger wins this game** after 100 hands. Final chips: the challenger 1,774 · texas-bot 1,226 · Apex 0.

- Apex was knocked out in hand 97 by texas-bot.
- Who had the most chips after each hand: the challenger (hand 1), then Apex (hands 2–3), then the challenger (hands 4–17), then texas-bot (hands 18–26), then the challenger (hands 27–100).
- From hand 82 on, the challenger's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 16 moves, 16 of them checks or folds.
- Biggest pots: hand 18, 1,336 chips to texas-bot; hand 97, 962 chips to texas-bot; hand 27, 950 chips to the challenger.

## [Apex knocks both opponents out](game-00512.md)

Apex's typical win: it takes big pots and ends the game early with every chip.

**Apex wins this game** after 51 hands. Final chips: Apex 3,000 · texas-bot 0 · the challenger 0.

- The challenger was knocked out in hand 21 by texas-bot. texas-bot was knocked out in hand 51 by Apex.
- Who had the most chips after each hand: Apex (hands 1–20), then texas-bot (hands 21–34), then Apex (hands 35–51).
- From hand 51 on, Apex's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 1 moves, 0 of them checks or folds.
- Biggest pots: hand 21, 1,542 chips to texas-bot; hand 50, 1,200 chips to Apex; hand 51, 748 chips to Apex.

## [Apex had a safe lead and still lost](game-00901.md)

Apex reached a lead nobody could catch, kept playing big pots, and lost the game. This is the weak spot the challenger's 'freeze when safe' rule avoids.

**texas-bot wins this game** after 77 hands. Final chips: texas-bot 3,000 · Apex 0 · the challenger 0.

- The challenger was knocked out in hand 8 by Apex. Apex was knocked out in hand 77 by texas-bot.
- Who had the most chips after each hand: Apex (hand 1), then the challenger (hands 2–5), then Apex (hands 6–67), then texas-bot (hands 68–77).
- From hand 42 on, Apex's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 73 moves, 21 of them checks or folds.
- Biggest pots: hand 77, 2,350 chips to texas-bot; hand 8, 2,150 chips to Apex; hand 66, 800 chips to texas-bot.

## [A texas-bot win](game-00261.md)

texas-bot wins: it hits strong hands and gets paid by callers.

**texas-bot wins this game** after 90 hands. Final chips: texas-bot 3,000 · the challenger 0 · Apex 0.

- The challenger was knocked out in hand 44 by texas-bot. Apex was knocked out in hand 90 by texas-bot.
- Who had the most chips after each hand: Apex (hands 1–8), then the challenger (hands 9–23), then texas-bot (hands 24–38), then Apex (hands 39–41), then texas-bot (hand 42), then Apex (hand 43), then texas-bot (hands 44–90).
- From hand 68 on, texas-bot's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 50 moves, 23 of them checks or folds.
- Biggest pots: hand 90, 1,626 chips to texas-bot; hand 23, 1,512 chips to texas-bot and the challenger; hand 44, 1,400 chips to texas-bot.

## [The closest finish](game-00033.md)

A game that went all 100 hands and was decided by a handful of chips.

**The challenger wins this game** after 100 hands. Final chips: the challenger 1,501 · Apex 1,499 · texas-bot 0.

- texas-bot was knocked out in hand 56 by Apex.
- Who had the most chips after each hand: the challenger (hand 1), then Apex (hand 2), then the challenger (hands 3–100).
- Biggest pots: hand 49, 968 chips to Apex; hand 56, 650 chips to Apex; hand 53, 610 chips to texas-bot and Apex.

## [The biggest pot](game-00897.md)

The game with the single biggest pot.

**Apex wins this game** after 87 hands. Final chips: Apex 3,000 · texas-bot 0 · the challenger 0.

- texas-bot was knocked out in hand 10 by Apex. The challenger was knocked out in hand 87 by Apex.
- Who had the most chips after each hand: Apex (hand 1), then texas-bot (hands 2–7), then Apex (hands 8–79), then the challenger (hands 80–83), then Apex (hand 84), then the challenger (hand 85), then Apex (hands 86–87).
- From hand 71 on, Apex's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 39 moves, 15 of them checks or folds.
- Biggest pots: hand 86, 2,998 chips to Apex; hand 8, 1,940 chips to Apex; hand 28, 848 chips to Apex.

## [Apex gives back a huge heads-up lead to the challenger](game-00426.md)

Apex was up 2,892 to 108 against the challenger, gave most of it back heads-up, then went all-in with ace-high and lost.

**The challenger wins this game** after 75 hands. Final chips: the challenger 3,000 · Apex 0 · texas-bot 0.

- texas-bot was knocked out in hand 27 by Apex. Apex was knocked out in hand 75 by the challenger.
- Who had the most chips after each hand: the challenger (hands 1–12), then texas-bot (hand 13), then Apex (hands 14–71), then the challenger (hands 72–75).
- From hand 52 on, Apex's lead could not be caught: it had more chips than the others together plus every blind still to come. After that it played 48 moves, 21 of them checks or folds.
- Biggest pots: hand 75, 2,464 chips to the challenger; hand 51, 2,160 chips to Apex; hand 14, 1,650 chips to Apex.
