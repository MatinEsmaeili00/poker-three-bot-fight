#!/usr/bin/env bash
# Clone the four original repositories at the pinned commits (pins.txt) into vendor/,
# create .venv with everything the server and the three bots need, and build Apex's Rust core.
# Nothing inside vendor/ is ever edited; build outputs go to build/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p vendor
grep -v '^#' pins.txt | while read -r folder commit url; do
  [ -z "$folder" ] && continue
  if [ ! -d "vendor/$folder/.git" ]; then git clone --quiet "$url" "vendor/$folder"; fi
  git -C "vendor/$folder" fetch --quiet origin
  git -C "vendor/$folder" checkout --quiet --detach "$commit"
  echo "vendor/$folder at $(git -C "vendor/$folder" rev-parse --short HEAD)"
done
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q numpy "websockets==13.1" "fastapi==0.115.0" "uvicorn[standard]==0.30.6" \
    "treys==0.1.8" "httpx==0.27.2" pytest maturin
CARGO_TARGET_DIR="$PWD/build/cargo" .venv/bin/maturin develop --release -m vendor/poker-tournament-ai/core/Cargo.toml
.venv/bin/python -m harness.check_engine
