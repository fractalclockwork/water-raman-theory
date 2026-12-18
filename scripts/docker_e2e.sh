#!/usr/bin/env bash
# End-to-end AIMD pipeline inside the docker/aimd image.
# Usage: ./scripts/docker_e2e.sh <smoke|full|shell>
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
MODE="${1:-smoke}"

die() { echo "ERROR: $*" >&2; exit 1; }

need() { command -v "$1" >/dev/null 2>&1 || die "missing $1 (run inside the AIMD container)"; }

run_stokes_fixture() {
  uv run python scripts/travis_raman_to_stokes.py \
    --travis-csv tests/fixtures/travis_raman_oh_stretch.csv
}

run_compare() {
  if [[ ! -f data/theory/water_dft_result.json ]]; then
    echo "WARN: data/theory/water_dft_result.json missing — running monomer DFT (slow)…"
    uv run python scripts/run_water_dft.py
  fi
  if [[ ! -d data/lab/water-raman/20261103-1629 ]]; then
    echo "Fetching lab series…"
    uv run python scripts/fetch_lab_data.py
  fi
  uv run python scripts/compare_monomer_aimd_lab.py
}

short_cp2k_eq() {
  # Smoke: ~50 MD steps instead of full 1 ps equilibration
  local bin
  if command -v cp2k.psmp >/dev/null 2>&1; then
    bin=cp2k.psmp
  elif command -v cp2k >/dev/null 2>&1; then
    bin=cp2k
  else
    die "missing cp2k.psmp/cp2k (run inside the AIMD container)"
  fi
  cd "$ROOT/aimd/cp2k"
  if [[ ! -f water32_eq.xyz ]]; then
    python3 "$ROOT/aimd/gromacs/build_box.py"
    cp -f "$ROOT/aimd/gromacs/water32_init.xyz" water32_eq.xyz
    cp -f "$ROOT/aimd/gromacs/water32_init.cell" water32_eq.cell
  fi
  CELL_ABC="$(tr -s ' ' < water32_eq.cell)"
  sed -e "s|\${CELL_ABC}|${CELL_ABC}|g" \
      -e "s|\${COORD_FILE}|water32_eq.xyz|g" \
      -e "s|STEPS 2000|STEPS 50|g" \
      eq.inp > eq.smoke.inp
  echo "Running short CP2K eq (50 steps) with $bin…"
  "$bin" -i eq.smoke.inp -o eq.smoke.out
  echo "Short CP2K finished → aimd/cp2k/eq.smoke.out"
  cd "$ROOT"
}

run_travis_preflight() {
  need uv
  echo "=== TRAVIS / Nyquist preflight (answers, stride ≤8, CSV glob) ==="
  uv run python scripts/aimd_travis_smoke.py
}

run_smoke() {
  need gmx
  need uv
  echo "=== smoke: TRAVIS preflight + GROMACS + short CP2K + fixture Stokes/compare ==="
  run_travis_preflight
  export AIMD_GMX_NVT_MDP=nvt.smoke.mdp
  ./scripts/run_aimd_pipeline.sh gromacs
  short_cp2k_eq
  run_stokes_fixture
  run_compare
  echo "=== smoke OK ==="
  echo "Artifacts: data/theory/aimd_raman_stokes.json data/theory/comparison_liquid.json"
  echo "Host-only TRAVIS smoke (no Docker/CP2K): uv run python scripts/aimd_travis_smoke.py"
}

run_full() {
  need gmx
  need uv
  echo "=== full: GROMACS → CP2K eq/prod → TRAVIS (manual/scripted) → Stokes/compare ==="
  ./scripts/run_aimd_pipeline.sh all
  echo
  echo "CP2K production complete. For TRAVIS Raman:"
  echo "  see aimd/travis/raman_batch.md"
  echo "Then:"
  echo "  uv run python scripts/travis_raman_to_stokes.py --travis-csv aimd/travis/spectrum_raman.csv"
  echo "  uv run python scripts/compare_monomer_aimd_lab.py"
  if [[ -f aimd/travis/spectrum_raman.csv ]]; then
    uv run python scripts/travis_raman_to_stokes.py --travis-csv aimd/travis/spectrum_raman.csv
    run_compare
  else
    echo "No aimd/travis/spectrum_raman.csv yet — finishing Stokes/compare with fixture so e2e artifacts exist."
    run_stokes_fixture
    run_compare
  fi
  echo "=== full pipeline stage complete ==="
}

case "$MODE" in
  smoke) run_smoke ;;
  full) run_full ;;
  shell) exec bash ;;
  *)
    echo "Usage: $0 <smoke|full|shell>"
    exit 1
    ;;
esac
