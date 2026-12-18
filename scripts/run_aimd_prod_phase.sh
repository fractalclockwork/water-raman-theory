#!/usr/bin/env bash
# Phase 2: CP2K production only (after successful eq), then Stokes if CSV exists.
# Prefer 1 MPI rank on single-GPU CUDA to avoid cuInit / multi-rank GPU races.
# Usage:
#   AIMD_RUN_ID=20261118T035557Z ./scripts/run_aimd_prod_phase.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

RUN_ID="${AIMD_RUN_ID:-$(cat data/runs/LATEST 2>/dev/null || date -u +%Y%m%dT%H%M%SZ)}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
mkdir -p "$RUN_DIR"

# Single-GPU safe defaults (override via env)
export AIMD_MPI_RANKS="${AIMD_MPI_RANKS:-1}"
export AIMD_OMP_THREADS="${AIMD_OMP_THREADS:-24}"
export OMP_NUM_THREADS="$AIMD_OMP_THREADS"
export OMP_PROC_BIND="${OMP_PROC_BIND:-close}"
export OMP_PLACES="${OMP_PLACES:-cores}"
export NVIDIA_VISIBLE_DEVICES="${NVIDIA_VISIBLE_DEVICES:-0}"

# Avoid pipefail+head SIGPIPE abort from cp2k --version
set +o pipefail
{
  echo "phase=cp2k_prod"
  echo "run_id=$RUN_ID"
  echo "date_utc=$(date -u -Iseconds)"
  echo "AIMD_MPI_RANKS=$AIMD_MPI_RANKS"
  echo "AIMD_OMP_THREADS=$AIMD_OMP_THREADS"
  command -v cp2k.psmp
  cp2k.psmp --version 2>&1 | head -4 || true
  nvidia-smi -L 2>&1 || true
} | tee "$RUN_DIR/prod_phase_env.txt" || true
set -o pipefail

echo "[$(date -u -Iseconds)] START cp2k_prod_phase ranks=$AIMD_MPI_RANKS omp=$AIMD_OMP_THREADS" \
  | tee -a "$RUN_DIR/timeline.txt"

t0=$(date +%s)
./scripts/run_aimd_pipeline.sh cp2k_prod
t1=$(date +%s)

echo "[$(date -u -Iseconds)] END cp2k_prod_phase wall_s=$((t1 - t0))" \
  | tee -a "$RUN_DIR/timeline.txt"

ln -sfn "$ROOT/aimd/cp2k/prod.out" "$RUN_DIR/prod.out"

# Throughput snapshot
python3 - "$ROOT/aimd/cp2k/prod.out" "$RUN_DIR/throughput.txt" <<'PY'
import re, sys
from pathlib import Path
out, thr = Path(sys.argv[1]), Path(sys.argv[2])
text = out.read_text(errors="replace") if out.exists() else ""
steps = [int(m.group(1)) for m in re.finditer(r"MD\|\s+Step number\s+(\d+)", text)]
max_step = max(steps) if steps else 0
ended = "PROGRAM ENDED" in text
lines = [
    "stage=cp2k_prod",
    f"max_md_step={max_step}",
    "target_steps=20000",
    f"program_ended={int(ended)}",
]
thr.write_text("\n".join(lines) + "\n")
print(thr.read_text())
PY

if [[ -f aimd/travis/spectrum_raman.csv ]]; then
  uv run python scripts/travis_raman_to_stokes.py --travis-csv aimd/travis/spectrum_raman.csv
  echo "travis_source=aimd/travis/spectrum_raman.csv" >"$RUN_DIR/raman_source.txt"
else
  echo "Prod done (or stopped). No spectrum_raman.csv yet — TRAVIS still required for real Raman."
  echo "travis_source=pending" >"$RUN_DIR/raman_source.txt"
fi

echo "=== prod phase finished for $RUN_ID ==="
