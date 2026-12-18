#!/usr/bin/env bash
# CP2K finite-field REFTRAJ (xp only) + watcher → TRAVIS Raman finish.
# Intended via Docker CUDA image (host GPU). Educational X-forward difference.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
RUN_ID="${AIMD_RUN_ID:-$(cat data/runs/LATEST 2>/dev/null || echo 20261118T035557Z)}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
POL="$ROOT/aimd/travis/polarizability"
INP="$POL/polarizability_xp.inp"
mkdir -p "$RUN_DIR"

if [[ ! -f "$INP" ]]; then
  echo "ERROR: missing $INP — run TRAVIS pol first" >&2
  exit 1
fi

# Official CP2K data path naming inside the image
sed -i 's/POTENTIAL_FILE_NAME POTENTIAL/POTENTIAL_FILE_NAME GTH_POTENTIALS/' \
  "$POL"/polarizability_*.inp 2>/dev/null || true

OMP="${AIMD_OMP_THREADS:-24}"
export OMP_NUM_THREADS="$OMP"

echo "[$(date -u -Iseconds)] START field_xp omp=$OMP" | tee -a "$RUN_DIR/timeline.txt" | tee -a "$RUN_DIR/field_xp_launch.log"

(
  cd "$POL"
  # Prefer CUDA build when present
  if command -v cp2k.psmp >/dev/null 2>&1; then
    CP2K=cp2k.psmp
  else
    CP2K=cp2k
  fi
  # Fresh outputs for this denser collect
  rm -f polarizability_xp.out polarizability_xp-wannier.xyz \
    polarizability_xp-pos-1.xyz polarizability_xp-1.ener \
    polarizability_xp-1.restart polarizability_xp-1.restart.bak-1 \
    polarizability_xp-RESTART.wfn polarizability_xp-RESTART.wfn.bak-1 \
    polarizability_xp-1_*.restart 2>/dev/null || true
  "$CP2K" -i polarizability_xp.inp -o polarizability_xp.out
)

echo "[$(date -u -Iseconds)] END field_xp" | tee -a "$RUN_DIR/timeline.txt" | tee -a "$RUN_DIR/field_xp_launch.log"
ls -la "$POL"/polarizability_xp-wannier.xyz | tee -a "$RUN_DIR/field_xp_launch.log"

# Hand off to TRAVIS Raman → Stokes/compare
echo "[$(date -u -Iseconds)] field_xp ended — launching TRAVIS finish" | tee "$RUN_DIR/field_xp_watcher.log"
"$ROOT/scripts/run_travis_raman_finish.sh" 2>&1 | tee "$RUN_DIR/travis_finish_launch.log"
echo done >"$RUN_DIR/travis_finish_done.txt"
echo "=== field_xp + TRAVIS finish complete for $RUN_ID ==="
