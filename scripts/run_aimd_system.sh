#!/usr/bin/env bash
# System-envelope AIMD: dual-socket MPI×OpenMP (+ GPU if available).
# Usage (inside container or via compose):
#   ./scripts/run_aimd_system.sh
# Env:
#   AIMD_MPI_RANKS (default 8 CPU / 4 CUDA compose)
#   AIMD_OMP_THREADS (default 6)
#   AIMD_RUN_ID (optional; default timestamp)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

RUN_ID="${AIMD_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
mkdir -p "$RUN_DIR"

export AIMD_MPI_RANKS="${AIMD_MPI_RANKS:-8}"
export AIMD_OMP_THREADS="${AIMD_OMP_THREADS:-6}"
export OMP_NUM_THREADS="$AIMD_OMP_THREADS"
export OMP_PROC_BIND="${OMP_PROC_BIND:-close}"
export OMP_PLACES="${OMP_PLACES:-cores}"

{
  echo "run_id=$RUN_ID"
  echo "date_utc=$(date -u -Iseconds)"
  echo "hostname=$(hostname 2>/dev/null || true)"
  echo "AIMD_MPI_RANKS=$AIMD_MPI_RANKS"
  echo "AIMD_OMP_THREADS=$AIMD_OMP_THREADS"
  echo "OMP_PROC_BIND=$OMP_PROC_BIND"
  echo "OMP_PLACES=$OMP_PLACES"
  echo "CP2K_DATA_DIR=${CP2K_DATA_DIR:-}"
  echo "nproc=$(nproc 2>/dev/null || true)"
  command -v cp2k.psmp && cp2k.psmp --version 2>&1 | head -5 || true
  command -v mpirun && mpirun --version 2>&1 | head -3 || true
  if command -v nvidia-smi >/dev/null 2>&1; then
    echo "--- nvidia-smi ---"
    nvidia-smi
  else
    echo "nvidia-smi: not available in this environment"
  fi
  free -h 2>/dev/null | head -3 || true
} >"$RUN_DIR/env.txt" 2>&1

echo "=== system AIMD run $RUN_ID ==="
echo "Logs → $RUN_DIR"
cat "$RUN_DIR/env.txt"

log_stage() {
  local name="$1"
  shift
  local t0 t1
  t0=$(date +%s)
  echo "[$(date -u -Iseconds)] START $name" | tee -a "$RUN_DIR/timeline.txt"
  "$@"
  t1=$(date +%s)
  echo "[$(date -u -Iseconds)] END $name wall_s=$((t1 - t0))" | tee -a "$RUN_DIR/timeline.txt"
}

# Background monitor: after prod starts, wait for MD step 100 and write throughput
monitor_prod_throughput() {
  local out="$ROOT/aimd/cp2k/prod.out"
  local tgt=100
  local waited=0
  while [[ $waited -lt 86400 ]]; do
    if [[ -f "$out" ]] && grep -q "MD| Step number[[:space:]]*$tgt\$\|MD| Step number[[:space:]]*$tgt " "$out" 2>/dev/null; then
      break
    fi
    # Also match CP2K format "MD| Step number                                                              100"
    if [[ -f "$out" ]] && grep -E "MD\| Step number[[:space:]]+$tgt[[:space:]]*$" "$out" >/dev/null 2>&1; then
      break
    fi
    sleep 30
    waited=$((waited + 30))
  done
  if [[ ! -f "$out" ]]; then
    echo "prod.out missing; no throughput" >"$RUN_DIR/throughput.txt"
    return 0
  fi
  python3 - "$out" "$RUN_DIR/throughput.txt" "$tgt" <<'PY'
import re, sys, datetime
from pathlib import Path
out_path, thr_path, tgt = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
text = out_path.read_text(errors="replace")
# PROGRAM STARTED AT ... and MD step times if present
started = re.search(r"PROGRAM STARTED AT\s+(.+)", text)
steps = [int(m.group(1)) for m in re.finditer(r"MD\|\s+Step number\s+(\d+)", text)]
max_step = max(steps) if steps else 0
# Prefer ENERGY lines near step tgt for crude timing via file mtime vs start
lines = []
lines.append(f"max_md_step={max_step}")
lines.append(f"target_step={tgt}")
if started:
    lines.append(f"program_started_at={started.group(1).strip()}")
# Estimate s/step from wall clock of this process start file if we have step>=tgt
# Use first/last occurrence timestamps unavailable → use file age from start string if parseable
s_per_step = None
try:
    # CP2K prints **** **** ******  **  PROGRAM STARTED AT  YYYY-MM-DD HH:MM:SS.mmm
    if started:
        # take first 19 chars as naive UTC-ish local
        t0 = datetime.datetime.strptime(started.group(1).strip()[:19], "%Y-%m-%d %H:%M:%S")
        age = (datetime.datetime.now() - t0).total_seconds()
        if max_step >= 1:
            s_per_step = age / max_step
except Exception as e:
    lines.append(f"parse_note={e!r}")
if s_per_step is not None and max_step >= tgt:
    lines.append(f"s_per_step_approx={s_per_step:.3f}")
    remaining = 20000 - max_step
    lines.append(f"eta_prod_remaining_h={remaining * s_per_step / 3600:.2f}")
    lines.append(f"eta_note=approx from wall since PROGRAM STARTED / max_step; Wannier slows later steps")
elif s_per_step is not None:
    lines.append(f"s_per_step_approx={s_per_step:.3f}")
    lines.append(f"note=step {tgt} not reached yet; max_step={max_step}")
else:
    lines.append("s_per_step_approx=unknown")
thr_path.write_text("\n".join(lines) + "\n")
print(thr_path.read_text())
PY
}

monitor_prod_throughput &
MON_PID=$!

log_stage gromacs ./scripts/run_aimd_pipeline.sh gromacs
log_stage cp2k_eq ./scripts/run_aimd_pipeline.sh cp2k_eq
log_stage cp2k_prod ./scripts/run_aimd_pipeline.sh cp2k_prod

kill "$MON_PID" 2>/dev/null || true
wait "$MON_PID" 2>/dev/null || true
# Final throughput snapshot
monitor_prod_throughput || true

# Copy key paths into run dir (symlinks)
ln -sfn "$ROOT/aimd/cp2k/eq.out" "$RUN_DIR/eq.out"
ln -sfn "$ROOT/aimd/cp2k/prod.out" "$RUN_DIR/prod.out"
ln -sfn "$ROOT/aimd/cp2k/water32_eq.xyz" "$RUN_DIR/water32_eq.xyz"

# Stokes + compare (real CSV if present, else fixture)
if [[ -f aimd/travis/spectrum_raman.csv ]]; then
  echo "Using real TRAVIS CSV" | tee -a "$RUN_DIR/timeline.txt"
  uv run python scripts/travis_raman_to_stokes.py --travis-csv aimd/travis/spectrum_raman.csv \
    | tee "$RUN_DIR/stokes.log"
  echo "travis_source=aimd/travis/spectrum_raman.csv" >"$RUN_DIR/raman_source.txt"
else
  echo "No spectrum_raman.csv — fixture Stokes (label in report)" | tee -a "$RUN_DIR/timeline.txt"
  uv run python scripts/travis_raman_to_stokes.py \
    --travis-csv tests/fixtures/travis_raman_oh_stretch.csv \
    | tee "$RUN_DIR/stokes.log"
  echo "travis_source=tests/fixtures/travis_raman_oh_stretch.csv" >"$RUN_DIR/raman_source.txt"
  echo "fixture=1" >>"$RUN_DIR/raman_source.txt"
fi

if [[ ! -f data/theory/water_dft_result.json ]]; then
  uv run python scripts/run_water_dft.py | tee "$RUN_DIR/monomer.log"
fi
if [[ ! -d data/lab/water-raman/20261103-1629 ]]; then
  uv run python scripts/fetch_lab_data.py | tee "$RUN_DIR/lab_fetch.log"
fi
uv run python scripts/compare_monomer_aimd_lab.py | tee "$RUN_DIR/compare.log"
cp -f data/theory/comparison_liquid.json "$RUN_DIR/comparison_liquid.json" 2>/dev/null || true

echo "=== system AIMD complete: $RUN_ID ==="
echo "$RUN_ID" >"$ROOT/data/runs/LATEST"
echo "$RUN_DIR"
