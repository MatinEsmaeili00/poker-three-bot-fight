"""Is the offline engine the one the tournament server runs, and is it the newest?

Checks, writing results/engine_check.json:
1. the newest commit of binaya07/ai-poker-server on GitHub (git ls-remote) vs. the pinned one;
2. SHA-256 of app/engine.py, app/server.py, app/config.py and config.toml in vendor/ vs. the
   same files on GitHub master;
3. which server version each bot repository's own offline simulator uses.

    python -m harness.check_engine
"""

import hashlib
import json
import re
import subprocess
import sys

from .paths import APEX, CHALLENGER, RESULTS, SERVER, TEXAS, read_pins

FILES = ["app/engine.py", "app/server.py", "app/config.py", "config.toml"]


def git(*args, cwd=SERVER):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    pinned, url = read_pins()["ai-poker-server"]
    head = git("rev-parse", "HEAD").strip()
    remote_master = git("ls-remote", url, "refs/heads/master").split()[0]
    git("fetch", "--quiet", "origin", "master")
    out = {"server_url": url, "pinned_commit": pinned, "vendor_head": head,
           "github_master_now": remote_master, "pinned_is_newest": pinned == remote_master == head,
           "files": {}}
    for rel in FILES:
        local = (SERVER / rel).read_bytes()
        upstream = subprocess.run(["git", "show", f"{remote_master}:{rel}"], cwd=SERVER,
                                  capture_output=True, check=True).stdout
        out["files"][rel] = {"vendor_sha256": sha(local), "github_master_sha256": sha(upstream),
                             "identical": local == upstream}
    last = git("log", "-1", "--format=%h %ad %s", "--date=short", remote_master, "--", "app/engine.py").strip()
    out["last_engine_change_on_master"] = last

    # What the bots' own simulators use.
    sims = {}
    get_engine = (APEX / "scripts" / "get_engine.py").read_text()
    apex_commit = re.search(r'PINNED_COMMIT = "([0-9a-f]+)"', get_engine).group(1)
    apex_hashes = dict(re.findall(r'"(app/\w+\.py)": "([0-9a-f]{64})"', get_engine))
    sims["poker-tournament-ai (arena/)"] = {
        "engine": "official engine imported unchanged (scripts/get_engine.py)",
        "pinned_commit": apex_commit, "same_as_master": apex_commit == remote_master,
        "pinned_hashes_match_master": all(apex_hashes.get(f) == out["files"][f]["github_master_sha256"]
                                          for f in apex_hashes)}
    guide = (CHALLENGER / "evaluation" / "README.md").read_text()
    ch_commit = re.search(r"checkout --detach ([0-9a-f]{40})", guide).group(1)
    sims["csc4444-poker-challenger (evaluation/)"] = {
        "engine": "official engine at a pinned commit (evaluation/README.md)",
        "pinned_commit": ch_commit, "same_as_master": ch_commit == remote_master}
    sims["texas-bot (sim/engine.py)"] = {
        "engine": "its own re-implementation ('Minimal no-limit hold'em engine'), not the official code",
        "pinned_commit": None, "same_as_master": False}
    out["bot_repo_simulators"] = sims
    out["this_repo_offline_arena"] = {
        "engine": "official app/engine.py imported from vendor/ai-poker-server (no copy, no edit)",
        "commit": head, "same_as_master": head == remote_master}

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "engine_check.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"server master on GitHub now : {remote_master}")
    print(f"pinned / vendor checkout    : {pinned} / {head}")
    print(f"last change to app/engine.py: {last}")
    for rel, f in out["files"].items():
        print(f"  {rel:15s} {'IDENTICAL' if f['identical'] else 'DIFFERENT'}  {f['vendor_sha256'][:16]}")
    for name, s in sims.items():
        print(f"  {name:42s} {s['pinned_commit'] or '-':42s} {'current' if s['same_as_master'] else 'NOT the official/current engine'}")
    ok = out["pinned_is_newest"] and all(f["identical"] for f in out["files"].values())
    print("OK: offline engine == the server's current master" if ok else "WARNING: offline engine differs from master")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
