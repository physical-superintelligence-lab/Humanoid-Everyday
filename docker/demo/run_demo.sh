#!/usr/bin/env bash
# Headless Humanoid Everyday demo: runs docker/demo/run_demo.py on a task zip.
# Usage: run_demo.sh [task.zip] [extra args for run_demo.py]
set -uo pipefail
ZIP=${1:-/data/compress_a_small_air_pump_g1.zip}; shift || true
if [[ ! -f "$ZIP" ]]; then
  echo "[demo] task zip $ZIP not found; fetch it with docker/fetch_task.sh <dir> <task> and mount <dir> at /data"
  echo "[demo] RESULT: FAIL"; exit 1
fi
cd /opt/humanoid_everyday
exec python3 docker/demo/run_demo.py "$ZIP" "$@"
