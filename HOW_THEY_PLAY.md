# How the three bots play, in plain English

This page explains what each bot is trying to do, how it makes a decision, and what we saw it
actually do across the recorded games. No code needed. Poker words are explained in the
[glossary](#glossary) at the bottom.

**The game they play.** Three bots sit at one table. Each starts with 1,000 chips. The blinds are
10 and 20 and never go up. A game lasts up to 100 hands. Whoever has the most chips at the end
wins, and it ends early if one bot wins every chip. Only first place counts.

**Where the numbers come from.** Every number below was measured in the recorded games. We know
every player's cards, so we can tell, for example, whether a bet was made with a real hand or with
nothing. The numbers come from the 1,002 offline games, which play exactly like the real server
([proof](results/verify/README.md)). They will be refreshed with the 10,000-game run when it finishes.

---

## The short version

| | **Apex** (your bot) | **texas-bot** | **The challenger** |
|---|---|---|---|
| Style in one line | Aggressive bettor and thief: bets a lot, gives up when someone fights back | Careful about what it bets, but calls too much | Tight before the flop, steals after it, then freezes once it is safely ahead |
| Games won | 34.4% | 17.1% | **48.5%** |
| Chips won or lost per game | **+191** | −168 | −23 |
| Plays the hand (puts chips in before the flop) | 48% of hands | 47% | 40% |
| Bets when nobody else has bet after the flop | 57% | 27% | 62% |
| Bets after the flop with no pair at all | 43% of its bets | 13% | 52% |
| Gives up when someone bets after the flop | 72% | 48% | 52% |
| Kept a lead it could not lose | lost 11 of 261 | lost 59 of 186 | **lost 0 of 419** |

**Who wins and why, in five sentences.** Apex wins the most chips, mostly from texas-bot. texas-bot
calls too often and only bets when it has a real hand, so it is easy to read. Usually texas-bot is
knocked out first, and then **the game is decided heads-up between Apex and the challenger. The
challenger wins 79% of those endings, even many where Apex starts with more chips.** The challenger
also gets ahead by the middle of the game more often than the others. Once its lead can no longer be
caught, it stops playing, so it never gives that lead back.

---

## Apex (your bot, [poker-tournament-ai](https://github.com/MatinEsmaeili00/poker-tournament-ai))

**The idea in one sentence.** Apex guesses which cards each opponent could be holding from the way
they have been betting. It plays the hand out thousands of times in its head, then picks the move
that gives it the best chance of **finishing the game in first place**.

**How it makes a decision, step by step**

1. **It watches everything.** After every move at the table, it updates what it knows about each
   opponent: how often they raise, how often they give up when someone bets, and how often they call.
2. **It keeps a list of possible hands for each opponent.** There are 1,326 possible two-card hands.
   After every action, Apex makes the likely ones count more. "He raised, so he probably has a good
   hand, unless he raises with everything."
3. **It imagines the rest of the hand 2,000 times.** Fast code (written in Rust) deals each opponent
   a hand from that list, deals the rest of the board, and sees who wins.
4. **It scores every possible move:** fold, check, call, five different bet sizes, and all-in. The
   score is not "how many chips will I win" but "how likely am I to end the game first." It also
   counts the chance that opponents fold to each bet size.
5. **It sets its risk level from the table.** Against passive opponents it plays safe and grinds
   slowly. Against aggressive ones it fights for more pots.
6. **Safety rules.** It goes all-in by choice only when its stack is short (about 27 big blinds or
   less) or the pot is already big compared with its stack. A raise has to be clearly better than
   just calling.

**What it did in the games**

- **Before the flop it plays a lot of hands.** If nobody has raised yet, it raises 48% of the time,
  just calls 24% (a "limp"), and folds 26%. If someone has raised, it folds 65%, calls 30%, and
  re-raises 5%.
- **After the flop it is the most active bettor** (together with the challenger). When nobody has
  bet, Apex bets 57% of the time. 43% of those bets are made with **no pair at all**. These are
  bluffs or bets on a draw.
- **When someone bets into it, it usually gives up: 72% of the time.** It continues mainly when it
  really has something.
- So most of what Apex wins comes **without a showdown**. It wins about 43 of every 100 hands it
  is dealt that way, more than either other bot.
- It reaches a showdown in only 6 of every 100 hands and wins 54% of them.
- It goes all-in in about 1 hand in 100 and wins 56% of those.

**Strengths**

- It takes chips from texas-bot steadily, about +173 per game. texas-bot bets only with real hands,
  so Apex can fold cheaply when texas-bot bets and keep betting when texas-bot checks.
- It wins the games that end early. When a game ends because someone loses all their chips, Apex is
  the winner 43% of the time, the most of the three.

**Weak spots**

- **Heads-up against the challenger, which is where most games are decided.** In 37% of games
  texas-bot is knocked out first and Apex is left alone with the challenger. The challenger wins 79%
  of those endings (298 of 375). Even when Apex starts the heads-up with more chips, it wins only
  about half the time (50 of 106). When the challenger starts ahead, it wins 90% (242 of 269).
  Against texas-bot heads-up, by contrast, Apex is excellent: it keeps 96% of its leads and wins 76%
  overall. [Game 426](games-in-english/game-00426.md) shows the pattern. Apex was up 2,892 to 108,
  gave most of it back over the next 20 hands, then re-raised and went all-in with ace-high and lost.
- **It keeps playing when it can no longer lose.** In 261 games, Apex reached a lead the others
  could not catch: it had more chips than the other two together, plus every blind still to come.
  In 11 of those games it kept playing big pots and lost. The challenger simply stops in that
  situation and lost 0 of 419. A "stop when the lead is safe" rule would have turned those 11 games
  (1.1% of all games) into wins.
- **It falls behind in the middle of the game.** At hand 50, Apex's typical stack is 841, below the
  1,000 it started with. The challenger's is 1,210. Apex makes its money in a few big pots and loses
  small ones along the way. When the game runs the full 100 hands, the challenger has often already
  locked first place.
- **It gives up a lot when bet into (72%).** The challenger bets 62% of the time when checked to,
  and more than half of those bets have nothing. Against it, Apex may be folding too often.
  (This is an idea to test, not something measured yet.)

---

## texas-bot ([longseason/texas-bot](https://github.com/longseason/texas-bot))

**The idea in one sentence.** A rewrite of the team's earlier "group-2" bot. It uses a fixed chart
for its starting hands, then estimates its chance of winning against the hands each opponent
probably holds, and compares that chance with the price of calling.

**How it makes a decision, step by step**

1. **Starting hands come from a chart.** All 169 kinds of starting hand are ranked. Whether it plays
   depends on its seat: it raises first with about the top 13% to 40% of hands, and 62% when only
   two players are left. It never just calls the big blind: it raises or folds.
2. **It guesses each opponent's hand from their actions.** A raiser is put on about the top 22% of
   hands and a re-raiser on the top 9%. After the flop, a half-pot bet keeps about 62% of their
   possible hands and an all-in keeps at most 25%. It also tracks each opponent's habits and widens
   or narrows these guesses.
3. **It simulates about 2,500 endings of the hand** (in pure Python, stopping at a 2-second limit).
4. **It compares its chance of winning with the price.** It calls if its chance beats the pot odds
   plus a small safety margin. It bets for value when its chance is at least 62% against one
   opponent, and raises when it is at least 80%. After raising before the flop, it follows up with a
   bet on the flop about 55% of the time.
5. **Short stack rule:** with 12 big blinds or fewer, it goes all-in or folds.

**What it did in the games**

- **Raise or fold, never limp.** If nobody has raised, it raises 47% of the time and folds 44%. It
  limped only 0.05% of the time.
- **It calls preflop raises more than the others:** 52% of the time. It folds 41% and re-raises 7%.
- **After the flop it rarely bets, but often calls.** When nobody has bet, it bets only 27% of the
  time, the least of the three. When someone bets, it calls 49% of the time, the most of the three.
- **Its bets are honest.** Only 13% of its bets after the flop are made with no pair. Most are made
  with a pair (45%) or with two pair or better (42%).
- It reaches a showdown the most (10 of every 100 hands) but wins only 49% of them.

**Strengths**

- It doesn't throw chips away with silly bluffs, and it plays a solid starting-hand chart.
- It wins its share of games that end early (38% of those), because when it does hit a big hand,
  it gets paid.

**Weak spots**

- **It is easy to read.** When it bets, it almost always has a pair or better, so opponents can fold
  cheaply. When it checks, it is usually weak, so opponents bet and take the pot.
- **It calls too much.** It pays off bets in many hands it ends up losing, and that is where its
  chips go: about −173 per game to Apex.
- **It doesn't protect a lead.** In 59 of the 186 games where its lead was already uncatchable, it
  kept playing and lost.

---

## The challenger ([GavinCouch/csc4444-poker-challenger](https://github.com/GavinCouch/csc4444-poker-challenger))

**The idea in one sentence.** It works out its share of the pot against the hands opponents
probably hold, using a fast simulator written in C. It compares that with the price, and above all
it plays for **first place under this tournament's rules**: once it cannot be caught, it stops
playing.

**How it makes a decision, step by step**

1. **It tracks each opponent's habits**: raises, calls and folds, counted separately before and after
   the flop. A player who raises all the time gets less credit for a strong hand when they raise again.
2. **It simulates 1,024 deals** (2,048 when the call is expensive), with opponents' hands drawn
   toward the stronger end when they have been betting.
3. **Before the flop** it raises first with hands above a bar that depends on its seat. It sizes the
   raise by how many players are in and how many have just called.
4. **After the flop** it bets when its share of the pot is clearly better than average. It also
   makes small "steal" bets (about 40% of the pot) when the opponents have shown they fold often.
   Its newest version prices each bet size against which opponents would likely call.
5. **Tournament rules, which make the biggest difference:**
   - If its chips are more than **everyone else's chips combined, plus the pot, plus every blind
     still to come**, it only checks or folds. First place is already guaranteed, so it takes no
     risk.
   - With two players left, it does the same once the remaining blinds cannot erase its lead.
   - On the very last hand, it calls if folding would make first place impossible.

**What it did in the games**

- **It is the tightest before the flop.** It plays only 40% of hands. If nobody has raised, it
  raises 36% of the time, limps 10%, and folds 48%. If someone has raised, it folds 63%.
- **After the flop it bets the most:** 62% of the time when nobody has bet. 52% of those bets are
  made with no pair: these are steals. When someone bets, it folds 52%, calls 38%, and raises 10%.
- **It wins the most showdowns:** 58.5%. When it goes all the way, it usually has the best hand.
- **It gets ahead by the middle of the game.** At hand 50 it has the most chips in 46% of games.
  Apex leads in 25% and texas-bot in 30%.
- **It locks in the win.** In 419 games it reached a lead that could not be caught, typically around
  hand 83. From then on it checked or folded 99.96% of the time, and **it lost none of those games**.

**Strengths**

- It plays the actual goal (first place at hand 100), not chips. In games that go the full 100
  hands, it wins 60% of them.
- It steals many small pots after the flop, and it wins most of its showdowns.

**Weak spots**

- **All or nothing.** It loses all its chips in 43% of games and finishes a clear second in only 76
  of 1,002. Its average chip result is slightly negative (−23 per game), even though it wins the
  most games.
- It wins only 19% of the games that end early. It is the first bot knocked out in 33% of games
  (texas-bot 38%, Apex 26%), and once it is out, the game is decided between the other two.

---

## How the three match up

| Pair | Who finishes ahead more often | Who wins the chips between them |
|---|---|---|
| Apex vs texas-bot | Apex, 65% of games | Apex, about +173 per game |
| Apex vs the challenger | the challenger, 58% | about even (Apex +18 per game) |
| The challenger vs texas-bot | the challenger, 58% | about even (texas-bot +5 per game) |

**After the first knock-out, two bots play heads-up, and that is where most games are decided:**

| Heads-up ending (who is left) | How often | Who wins it | The leader at the start went on to win |
|---|---|---|---|
| Apex vs the challenger (texas-bot out first) | 37% of games | the challenger 79%, Apex 21% | Apex 50 of 106, the challenger 242 of 269 |
| Apex vs texas-bot (the challenger out first) | 33% | Apex 76%, texas-bot 24% | Apex 126 of 131, texas-bot 73 of 200 |
| texas-bot vs the challenger (Apex out first) | 25% | the challenger 66%, texas-bot 34% | texas-bot 66 of 104, the challenger 131 of 151 |

The challenger holds on to its heads-up leads (86% to 90%). Apex holds on to its leads against
texas-bot (96%) but **not against the challenger (47%)**. Apex's heads-up play against the
challenger is the single biggest thing between Apex and more wins.

It works a bit like rock-paper-scissors with a twist:

- **Apex beats texas-bot** on chips because texas-bot is readable and calls too much.
- **The challenger beats both on wins**, not by winning more chips, but by getting ahead early and
  then refusing to give the lead back.
- **Many games are decided by a bust-out.** 28% of games end early. When that happens, Apex (43%)
  and texas-bot (38%) win most of them. When the game runs the full 100 hands (72%), the challenger
  wins 60%.

Seat matters a little but evenly: every bot sat in every seat equally often with the same cards, so
the comparison is fair.

---

## Read a game yourself

- [Games told in plain English](games-in-english/README.md): selected real-server games, hand by hand
  ("Apex raises to 60, texas-bot calls...").
- Any game, as a story: `python -m harness.story results/live-1k 17` (game 17 of the live run).

---

## Glossary

| Word | Meaning |
|---|---|
| **Hand** | One deal of cards, from the blinds to the pot being paid. A game has up to 100 hands. |
| **Dealer / button** | The player who acts last after the flop. The role moves one seat each hand. |
| **Small blind / big blind** | Forced bets of 10 and 20 posted before the cards, by the two players after the dealer. |
| **Before the flop (preflop)** | Betting after each player gets 2 private cards. |
| **Flop / turn / river** | 3, then 1, then 1 shared cards placed face up, each followed by a round of betting. |
| **Check** | Pass without betting (only allowed when nobody has bet). |
| **Bet / raise** | Put chips in / put in more than the current bet. Others must match it or fold. |
| **Call** | Match the current bet. |
| **Limp** | Just call the big blind before the flop instead of raising. |
| **Fold** | Give up the hand and the chips already put in. |
| **All-in** | Put every remaining chip in. |
| **Showdown** | After the last betting round, the remaining players show their cards; the best 5-card hand wins. |
| **Pot** | All chips bet in the hand. |
| **Side pot** | When a player is all-in for less, the extra chips others bet form a separate pot they can't win. |
| **Bluff** | Betting with a weak hand so that better hands fold. |
| **Steal** | A bet, often small, that wins because everyone else folds. |
| **Pot odds / price** | What a call costs compared with what you can win. A call of 50 into a pot of 150 needs to win 25% of the time. |
| **Range** | All the hands an opponent could have, given how they've played. |
| **Monte Carlo** | Estimating a chance by simulating many random deals. |
| **VPIP** | "Voluntarily put money in the pot": share of hands a player calls or raises before the flop. |
| **PFR** | Share of hands a player raises before the flop. |
| **Bust / knocked out** | Losing all your chips. |
| **Safe lead** | A lead the others can't catch: more chips than the others combined plus every blind still to come. |
