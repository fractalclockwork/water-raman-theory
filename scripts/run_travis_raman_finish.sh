#!/usr/bin/env bash
# After polarizability_xp CP2K finishes: TRAVIS raman → spectrum CSV → Stokes/compare.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
RUN_ID="${AIMD_RUN_ID:-$(cat data/runs/LATEST 2>/dev/null || echo 20261118T035557Z)}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
POL="$ROOT/aimd/travis/polarizability"
TRAV="$ROOT/aimd/travis"

# Locate Wannier output from field job
WANNIER=$(ls -1 "$POL"/polarizability_xp*wannier*.xyz 2>/dev/null | head -1 || true)
if [[ -z "${WANNIER}" ]]; then
  echo "ERROR: no polarizability_xp Wannier XYZ yet under $POL" >&2
  exit 1
fi
# TRAVIS hardcodes polarizability_xp-wannier.xyz
if [[ "$(basename "$WANNIER")" != "polarizability_xp-wannier.xyz" ]]; then
  cp -f "$WANNIER" "$POL/polarizability_xp-wannier.xyz"
fi

# Prefer denser collect symlink/current; fall back to s8 then s20.
TRAJ="$TRAV/water32_prod-wannier_current.xyz"
if [[ ! -e "$TRAJ" ]]; then
  if [[ -f "$TRAV/water32_prod-wannier_s8.xyz" ]]; then
    TRAJ="$TRAV/water32_prod-wannier_s8.xyz"
  else
    TRAJ="$TRAV/water32_prod-wannier_s20.xyz"
  fi
fi
echo "[$(date -u -Iseconds)] START travis_raman_pass_b traj=$(basename "$TRAJ")" | tee -a "$RUN_DIR/timeline.txt"
(
  cd "$TRAV"
  travis -nocolor -p "$(basename "$TRAJ")" -i raman_answers.txt 2>&1 | tee raman_pass_b.log
)
echo "[$(date -u -Iseconds)] END travis_raman_pass_b" | tee -a "$RUN_DIR/timeline.txt"

# May 2021 Ubuntu TRAVIS names: raman_spectrum_{unpol,para,ortho}_H2O.csv
# Prefer unpolarized; fall back to older spectrum_raman*.csv naming.
shopt -s nullglob
CANDS=(
  "$TRAV"/raman_spectrum_unpol_*.csv
  "$TRAV"/spectrum_raman*.csv
  "$POL"/spectrum_raman*.csv
  "$TRAV"/raman_spectrum_para_*.csv
)
shopt -u nullglob
CSV="${CANDS[0]:-}"
if [[ -z "$CSV" || ! -f "$CSV" ]]; then
  echo "ERROR: no raman_spectrum_unpol_*.csv / spectrum_raman*.csv — check raman_pass_b.log" >&2
  exit 2
fi
cp -f "$CSV" "$TRAV/spectrum_raman.csv"
echo "Using TRAVIS CSV: $CSV"
echo "travis_source=$CSV" | tee "$RUN_DIR/raman_source.txt"
echo "fixture=0" >>"$RUN_DIR/raman_source.txt"

uv run python scripts/travis_raman_to_stokes.py --travis-csv "$TRAV/spectrum_raman.csv" \
  | tee "$RUN_DIR/stokes.log"
uv run python scripts/compare_monomer_aimd_lab.py | tee "$RUN_DIR/compare.log"
cp -f data/theory/comparison_liquid.json "$RUN_DIR/comparison_liquid.json"
echo "=== TRAVIS Raman finish OK → $TRAV/spectrum_raman.csv ==="
