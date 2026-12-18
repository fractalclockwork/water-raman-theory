#!/usr/bin/env bash
# Host-side progress scraper while field_xp runs in Docker.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN_ID="${AIMD_RUN_ID:-20261118T035557Z}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
OUT="$ROOT/aimd/travis/polarizability/polarizability_xp.out"
PROG="$RUN_DIR/field_xp_progress.txt"
: >"$PROG"
echo "[$(date -u -Iseconds)] watcher start" | tee -a "$PROG"
while true; do
  step="?"
  if [[ -f "$OUT" ]]; then
    step=$(rg -o 'Step number\s+[0-9]+' "$OUT" 2>/dev/null | tail -1 | awk '{print $3}' || echo "?")
    if rg -q 'PROGRAM ENDED AT' "$OUT" 2>/dev/null; then
      echo "[$(date -u -Iseconds)] field_xp_step=$step PROGRAM_ENDED" | tee -a "$PROG"
      exit 0
    fi
  fi
  echo "[$(date -u -Iseconds)] field_xp_step=$step" | tee -a "$PROG"
  sleep 180
done
