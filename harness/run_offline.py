"""Play many games offline, in parallel, and record every one.

Game i uses deck seed `seed_base + i // 6` and seat order `ORDERS[i % 6]`: each deck seed is
played 6 times, once in every seating of the three bots, so each bot gets each seat with the
same cards (fewer lucky draws in the comparison).

    python -m harness.run_offline --games 1002 --out results/offline-1k --seed-base 1
    python -m harness.run_offline --games 10002 --out results/offline-10k --seed-base 100001

Output in --out:
    games-NNNNN-MMMMM.jsonl.gz   one JSON line per game, every hand (cards, actions, payouts)
    summary.json / summary.md    written by harness.analyze
"""

import argparse
import gzip
import itertools
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from .bots import BOTS

ORDERS = list(itertools.permutations(BOTS))
CHUNK = 1000                         # games per output file


def game_plan(i, seed_base, lineup=BOTS):
    orders = list(itertools.permutations(lineup))
    return {"game": i, "deck_seed": seed_base + i // 6, "order": list(orders[i % 6])}


def _init():
    os.environ.setdefault("OMP_NUM_THREADS", "1")


def _play(plan):
    from .arena import play_game
    result = play_game(plan["order"], plan["deck_seed"], plan.get("bot_seeds"))
    return {"game": plan["game"], **result}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--games", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed-base", type=int, default=1)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    ap.add_argument("--lineup", default=",".join(BOTS), help="three bot names (s1,s2,s3 = scripted test bots)")
    args = ap.parse_args(argv)
    lineup = tuple(args.lineup.split(","))

    from .bots import make_seat
    make_seat("challenger", "warmup", 0)      # compile the challenger's C kernel once, before forking

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plans = [game_plan(i, args.seed_base, lineup) for i in range(args.games)]
    (out / "plan.json").write_text(json.dumps({"games": args.games, "seed_base": args.seed_base,
                                               "orders": list(itertools.permutations(lineup)), "workers": args.workers}, indent=1) + "\n")
    done, buffer, start = 0, {}, time.time()
    next_to_write, files = 0, {}

    def sink(chunk):
        if chunk not in files:
            lo, hi = chunk * CHUNK, min(args.games, (chunk + 1) * CHUNK) - 1
            files[chunk] = gzip.open(out / f"games-{lo:05d}-{hi:05d}.jsonl.gz", "wt", compresslevel=9)
        return files[chunk]

    with Pool(args.workers, initializer=_init) as pool:
        for result in pool.imap_unordered(_play, plans, chunksize=2):
            buffer[result["game"]] = result
            while next_to_write in buffer:            # keep files in game order
                r = buffer.pop(next_to_write)
                sink(next_to_write // CHUNK).write(json.dumps(r, separators=(",", ":")) + "\n")
                if (next_to_write + 1) % CHUNK == 0 or next_to_write + 1 == args.games:
                    files.pop(next_to_write // CHUNK).close()
                next_to_write += 1
            done += 1
            if done % 100 == 0 or done == args.games:
                rate = done / (time.time() - start)
                print(f"{done}/{args.games} games  {rate:.1f}/s  eta {(args.games - done) / rate:.0f}s", flush=True)
    for f in files.values():
        f.close()
    if lineup == BOTS:
        from .analyze import write_summary
        write_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
