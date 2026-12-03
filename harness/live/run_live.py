"""Play many live games on parallel tables (one real server per table), recording every game.

Same game plan as the offline runner: game i uses deck seed `seed_base + i // 6` and seating
`i % 6`, so a live run and an offline run with the same --seed-base deal the same cards.

    python -m harness.live.run_live --games 1002 --tables 16 --out results/live-1k --seed-base 1
    python -m harness.live.run_live --games 30 --tables 10 --lineup s1,s2,s3 --out results/verify/live

Resumable: games already in <out>/done/ are skipped. Raw files go to runs/<out name>/.
"""

import argparse
import asyncio
import gzip
import json
import shutil
import sys
import time
from pathlib import Path

from ..bots import BOTS
from ..paths import RUNS
from ..run_offline import CHUNK, game_plan
from .record import load_events, to_record
from .table import play_live

PORT_BASE = 18100


async def worker(table, queue, out, rawroot, progress, keep_raw):
    port = PORT_BASE + table
    while True:
        try:
            plan = queue.get_nowait()
        except asyncio.QueueEmpty:
            return
        i = plan["game"]
        gamedir = rawroot / f"game-{i:05d}"
        for attempt in range(3):
            status = await play_live(i, plan["order"], plan["deck_seed"], port, gamedir)
            if status["ok"]:
                break
            print(f"table {table}: game {i} failed ({status.get('error')}), attempt {attempt + 1}", flush=True)
            await asyncio.sleep(2)
        status["table"] = table
        status["attempts"] = attempt + 1
        if status["ok"]:
            record = to_record(load_events(status["flight"]), i, plan["order"], plan["deck_seed"], status.get("seconds"))
            for name in plan["order"]:
                if status.get(f"{name}_exit") is not None:           # the process ended before we stopped it
                    record["stats"][name]["crashed"] = True
            record["live"] = {k: status[k] for k in status if k.endswith("_exit") or k in ("port", "table", "attempts")}
            (out / "done" / f"{i:05d}.json").write_text(json.dumps(record, separators=(",", ":")))
        else:
            (out / "failed").mkdir(exist_ok=True)
            (out / "failed" / f"{i:05d}.json").write_text(json.dumps(status))
        if not keep_raw and status["ok"]:
            for sub in ("apex",):                                      # Apex's own logs are large; keep the rest
                shutil.rmtree(gamedir / sub, ignore_errors=True)
        progress["done"] += 1
        n, total = progress["done"], progress["total"]
        if n % 10 == 0 or n == total:
            rate = n / (time.time() - progress["start"])
            print(f"{n}/{total} live games  {rate * 60:.1f}/min  eta {(total - n) / rate / 60:.0f} min", flush=True)


def pack(out, games):
    """done/*.json -> games-NNNNN-MMMMM.jsonl.gz in game order (same layout as offline)."""
    done = sorted((out / "done").glob("*.json"))
    records = [json.loads(p.read_text()) for p in done]
    records.sort(key=lambda r: r["game"])
    for lo in range(0, games, CHUNK):
        hi = min(games, lo + CHUNK) - 1
        chunk = [r for r in records if lo <= r["game"] <= hi]
        if chunk:
            with gzip.open(out / f"games-{lo:05d}-{hi:05d}.jsonl.gz", "wt", compresslevel=9) as f:
                for r in chunk:
                    f.write(json.dumps(r, separators=(",", ":")) + "\n")
    return records


async def main_async(args):
    lineup = tuple(args.lineup.split(","))
    out = Path(args.out)
    (out / "done").mkdir(parents=True, exist_ok=True)
    rawroot = RUNS / out.name
    rawroot.mkdir(parents=True, exist_ok=True)
    (out / "plan.json").write_text(json.dumps({"games": args.games, "seed_base": args.seed_base,
                                               "lineup": lineup, "tables": args.tables}, indent=1) + "\n")
    done = {int(p.stem) for p in (out / "done").glob("*.json")}
    queue = asyncio.Queue()
    for i in range(args.games):
        if i not in done:
            queue.put_nowait(game_plan(i, args.seed_base, lineup))
    progress = {"done": 0, "total": queue.qsize(), "start": time.time()}
    print(f"{progress['total']} games to play on {args.tables} tables ({len(done)} already done)", flush=True)
    await asyncio.gather(*(worker(t, queue, out, rawroot, progress, args.keep_raw) for t in range(args.tables)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--games", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed-base", type=int, default=1)
    ap.add_argument("--tables", type=int, default=12)
    ap.add_argument("--lineup", default=",".join(BOTS))
    ap.add_argument("--keep-raw", action="store_true", help="also keep Apex's own per-game logs")
    args = ap.parse_args(argv)
    asyncio.run(main_async(args))
    records = pack(Path(args.out), args.games)
    print(f"{len(records)} games recorded in {args.out}")
    if tuple(args.lineup.split(",")) == BOTS:
        from ..analyze import write_summary
        write_summary(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
