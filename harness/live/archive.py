"""Pack the raw files of a live run (runs/<name>/game-*/) into results/<name>/raw/.

    python -m harness.live.archive live-1k

server-flight.jsonl.gz   every server event of every game, one JSON line each, with "game":
                         deals (all hole cards), every action received (accepted or rejected,
                         with the error), payouts, times
observer.jsonl.gz        every message the instructor connection received (the public table, as
                         the browser UI shows it), with "game" and arrival time
bot-output.tar.gz        each bot program's console output per game
"""

import gzip
import io
import json
import sys
import tarfile

from ..paths import RESULTS, RUNS


def main(argv=None):
    name = (argv or sys.argv[1:])[0]
    src, dst = RUNS / name, RESULTS / name / "raw"
    dst.mkdir(parents=True, exist_ok=True)
    games = sorted(src.glob("game-*"))
    with gzip.open(dst / "server-flight.jsonl.gz", "wt", compresslevel=9) as flight, \
            gzip.open(dst / "observer.jsonl.gz", "wt", compresslevel=9) as view, \
            tarfile.open(dst / "bot-output.tar.gz", "w:gz") as tar:
        for d in games:
            g = int(d.name.split("-")[1])
            for line in open(d / "server-flight.jsonl"):
                flight.write(json.dumps({"game": g, **json.loads(line)}, separators=(",", ":")) + "\n")
            with gzip.open(d / "observer.jsonl.gz", "rt") as f:
                for line in f:
                    view.write(f'{{"game":{g},{line[1:]}')
            for out in sorted(d.glob("*.out")):
                data = out.read_bytes()
                info = tarfile.TarInfo(f"{d.name}/{out.name}")
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
    print(f"packed {len(games)} games into {dst}")


if __name__ == "__main__":
    main()
