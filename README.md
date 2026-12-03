# Three-bot fight: Apex vs texas-bot vs the challenger

Three CSC 4444 poker bots play each other on the official tournament server,
[binaya07/ai-poker-server](https://github.com/binaya07/ai-poker-server). Every game is recorded.

| Bot | Repository | Commit |
|---|---|---|
| **Apex** | [MatinEsmaeili00/poker-tournament-ai](https://github.com/MatinEsmaeili00/poker-tournament-ai) | `125b4d2` |
| **texas-bot** | [longseason/texas-bot](https://github.com/longseason/texas-bot) | `fd2a2ea` |
| **challenger** | [GavinCouch/csc4444-poker-challenger](https://github.com/GavinCouch/csc4444-poker-challenger) | `cacf871` |
| server | [binaya07/ai-poker-server](https://github.com/binaya07/ai-poker-server) | `0382d60` (master) |

None of the original repositories is changed. `setup.sh` clones them into `vendor/`
(not committed) at the commits in [`pins.txt`](pins.txt), and the harness imports or runs
their code exactly as shipped.

## Status

| Stage | State |
|---|---|
| 1. Fresh clones at the newest commits, environment built | done |
| 2. Offline engine is the server's current code | **done**: identical files (below) |
| 3. Offline arena + bot adapters | **done**: `harness/arena.py`, `harness/bots.py` (60-game smoke test: 0 illegal, 0 timeouts) |
| 4. Live harness (real server, real bot clients) | **done**: `harness/live/` (2-game smoke test replays identically offline) |
| 5. Same seeds online and offline give the same games | **done**: 300 of 300 test games identical, 6,325 hands ([report](results/verify/README.md)) |
| 6. 1,000 games | offline **done** ([summary](results/offline-1k/summary.md)); live on the real server running (same seeds) |
| 7. 10,000 games | offline running |

## Is the offline engine the same as the online server, and current?

`python -m harness.check_engine` ([`results/engine_check.json`](results/engine_check.json)):

- The server's newest commit on GitHub is `0382d60`. The pinned checkout is that commit.
- `app/engine.py`, `app/server.py`, `app/config.py` and `config.toml` are byte-for-byte identical
  to GitHub master. The engine last changed on 2026-11-30 (`643a594`).
- The offline arena here imports that `app/engine.py`. It does not copy or rewrite it.

Offline simulators inside the bot repositories:

| Repository | Engine | Current? |
|---|---|---|
| poker-tournament-ai `arena/` | official engine, pinned `0382d60` | yes |
| csc4444-poker-challenger `evaluation/` | official engine, pinned `0382d60` | yes |
| texas-bot `sim/engine.py` | its own rewrite of the rules | not the official engine |
