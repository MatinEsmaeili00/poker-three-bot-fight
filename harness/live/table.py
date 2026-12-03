"""One live game: the real server process, each bot's own client program, an instructor.

1. start the server (harness/live/serve.py) on its own port with the game's deck seed;
2. connect the instructor as an observer, as the browser UI does;
3. start the bot programs one at a time, each with the command its README gives, and wait
   until it is seated, so the join (seat) order is the planned one;
4. press Start ("resume"), let the match play out with the server's own pacing (0.5 s between
   hands, 5 s turn timeout), stop at match_complete;
5. stop every process; turn the server's flight log into a game record (harness/live/record.py).

Every bot process starts fresh for each game, as in the offline arena (no memory between
games). Raw files (flight log, the instructor's view of every broadcast, each bot's output and
Apex's own logs) stay in runs/<run>/game-NNNNN/.
"""

import asyncio
import gzip
import json
import os
import shutil
import signal
import sys
import time
from pathlib import Path

import websockets

from ..paths import APEX, CHALLENGER, ROOT, TEXAS

PY = sys.executable
NAMES = {"apex": "Apex", "texas": "texas-bot", "challenger": "challenger"}


def bot_command(name, url, gamedir):
    """The command each bot's README gives, with this game's URL (cwd = its repository)."""
    if name == "apex":
        models = gamedir / "apex" / "opponents.json"
        models.parent.mkdir(parents=True, exist_ok=True)
        return [PY, "-m", "apex", "--player-id", "apex", "--name", "Apex", "--url", url,
                "--models", str(models), "--logs", str(gamedir / "apex" / "logs")], APEX
    if name == "texas":
        return [PY, "run_bot.py", "texas", url, "--name", "texas-bot", "--quiet"], TEXAS
    if name == "challenger":
        return [PY, "-m", "bot", "challenger", url, "--name", "challenger"], CHALLENGER
    return [PY, "-m", "harness.live.scripted", name, url], ROOT     # test bots s1, s2, s3


def _env():
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"        # leave the vendor clones untouched
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("PYTHONPATH", None)
    return env


async def _stop(proc, grace=3.0):
    if proc is None or proc.returncode is not None:
        return
    try:
        proc.send_signal(signal.SIGINT)
        await asyncio.wait_for(proc.wait(), grace)
    except (asyncio.TimeoutError, ProcessLookupError):
        try:
            proc.kill()
            await proc.wait()
        except ProcessLookupError:
            pass


async def _health(port, deadline):
    while time.time() < deadline:
        try:
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"GET /health HTTP/1.0\r\n\r\n")
            await w.drain()
            data = await r.read()
            w.close()
            if b"200" in data.split(b"\r\n", 1)[0]:
                return True
        except OSError:
            pass
        await asyncio.sleep(0.1)
    return False


async def play_live(game, order, deck_seed, port, gamedir, max_seconds=1800):
    """Play one live game. Returns a dict with the paths of the raw files and the outcome."""
    gamedir = Path(gamedir)
    if gamedir.exists():
        shutil.rmtree(gamedir)
    gamedir.mkdir(parents=True)
    flight = gamedir / "server-flight.jsonl"
    url = f"ws://127.0.0.1:{port}/ws"
    env = _env()
    procs = {}
    logs = []
    status = {"game": game, "order": list(order), "deck_seed": deck_seed, "port": port, "ok": False}
    server_log = open(gamedir / "server.log", "w")
    logs.append(server_log)
    server = await asyncio.create_subprocess_exec(
        PY, "-m", "harness.live.serve", "--port", str(port), "--seed", str(deck_seed), "--record", str(flight),
        cwd=ROOT, env=env, stdout=server_log, stderr=subprocess_stdout())
    view = gzip.open(gamedir / "observer.jsonl.gz", "wt")
    try:
        if not await _health(port, time.time() + 60):
            raise RuntimeError("server did not start")
        async with websockets.connect(url, max_size=2 ** 23, ping_interval=None) as ws:
            latest = {}
            changed = asyncio.Event()

            async def reader():
                async for raw in ws:
                    view.write(f'{{"t":{time.time():.4f},"m":{raw}}}\n')
                    msg = json.loads(raw)
                    if msg.get("type") == "state":
                        latest.clear()
                        latest.update(msg["payload"])
                        changed.set()

            task = asyncio.create_task(reader())

            async def wait_for(pred, seconds):
                end = time.time() + seconds
                while not pred():
                    changed.clear()
                    left = end - time.time()
                    if left <= 0 or task.done():
                        return False
                    try:
                        await asyncio.wait_for(changed.wait(), min(left, 1.0))
                    except asyncio.TimeoutError:
                        pass
                return True

            await ws.send(json.dumps({"type": "observe"}))
            for name in order:
                cmd, cwd = bot_command(name, url, gamedir)
                out = open(gamedir / f"{name}.out", "w")
                logs.append(out)
                procs[name] = await asyncio.create_subprocess_exec(*cmd, cwd=cwd, env=env, stdout=out, stderr=out)
                seated = await wait_for(lambda: name in [p["id"] for p in latest.get("players", [])], 120)
                if not seated:
                    raise RuntimeError(f"{name} did not join")
            seats = [p["id"] for p in latest["players"]]
            if seats != list(order):
                raise RuntimeError(f"seat order {seats} != planned {order}")
            start = time.time()
            await ws.send(json.dumps({"type": "resume"}))          # the instructor presses Start
            finished = await wait_for(lambda: latest.get("match_complete") and latest.get("phase") == "WAITING",
                                      max_seconds)
            status["seconds"] = round(time.time() - start, 2)
            if not finished:
                raise RuntimeError("game did not finish in time" if not task.done() else "observer disconnected")
            status["ok"] = True
            task.cancel()
    except Exception as error:
        status["error"] = repr(error)
    finally:
        for name, proc in procs.items():
            status[f"{name}_exit"] = proc.returncode            # None = still running (normal)
        await asyncio.gather(*(_stop(p) for p in procs.values()))
        await _stop(server)
        view.close()
        for f in logs:
            f.close()
    status["flight"] = str(flight)
    return status


def subprocess_stdout():
    return asyncio.subprocess.STDOUT
