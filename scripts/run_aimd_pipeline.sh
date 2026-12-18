#!/usr/bin/env bash
# Orchestrate GROMACS pre-eq → CP2K AIMD (educational 32-water liquid).
# Usage: ./scripts/run_aimd_pipeline.sh <gromacs|cp2k_eq|cp2k_prod|all>
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GMX_DIR="$ROOT/aimd/gromacs"
CP2K_DIR="$ROOT/aimd/cp2k"
STAGE="${1:-}"

die() { echo "ERROR: $*" >&2; exit 1; }

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "missing command: $1"
}

find_cp2k() {
  if command -v cp2k.psmp >/dev/null 2>&1; then
    echo cp2k.psmp
  elif command -v cp2k.popt >/dev/null 2>&1; then
    echo cp2k.popt
  elif command -v cp2k >/dev/null 2>&1; then
    echo cp2k
  else
    die "CP2K not found (tried cp2k.psmp, cp2k.popt, cp2k). Install open-source CP2K or skip this stage."
  fi
}

# Launch CP2K with optional MPI: AIMD_MPI_RANKS>1 uses mpirun.
# AIMD_OMP_THREADS sets OMP_NUM_THREADS for the run.
run_cp2k() {
  local bin="$1" inp="$2" out="$3"
  local ranks="${AIMD_MPI_RANKS:-1}"
  local omp="${AIMD_OMP_THREADS:-${OMP_NUM_THREADS:-4}}"
  export OMP_NUM_THREADS="$omp"
  export OMP_PROC_BIND="${OMP_PROC_BIND:-close}"
  export OMP_PLACES="${OMP_PLACES:-cores}"
  echo "CP2K launch: bin=$bin ranks=$ranks omp=$omp inp=$inp"
  if [[ "$ranks" -gt 1 ]] && command -v mpirun >/dev/null 2>&1; then
    mpirun -np "$ranks" "$bin" -i "$inp" -o "$out"
  else
    "$bin" -i "$inp" -o "$out"
  fi
}

run_gromacs() {
  need_cmd gmx
  need_cmd python3
  cd "$GMX_DIR"
  python3 build_box.py
  gmx grompp -f minim.mdp -c water32_init.gro -p topol.top -o em.tpr -maxwarn 2
  gmx mdrun -deffnm em
  # Fixed-density NVT (N=32 box is ~0.99 nm — NPT with short cutoffs is unreliable).
  # Optional: AIMD_GMX_NVT_MDP=nvt.smoke.mdp for docker smoke (~20 ps).
  local nvt_mdp="${AIMD_GMX_NVT_MDP:-nvt.mdp}"
  gmx grompp -f "$nvt_mdp" -c em.gro -p topol.top -o nvt.tpr -maxwarn 2
  gmx mdrun -deffnm nvt
  cp -f nvt.gro water32_eq.gro
  python3 "$CP2K_DIR/convert_gro_to_xyz.py" \
    --gro water32_eq.gro \
    --xyz "$CP2K_DIR/water32_eq.xyz" \
    --cell "$CP2K_DIR/water32_eq.cell"
  echo "GROMACS done → $GMX_DIR/water32_eq.gro and $CP2K_DIR/water32_eq.xyz"
}

run_cp2k_eq() {
  local bin
  bin="$(find_cp2k)"
  cd "$CP2K_DIR"
  if [[ ! -f water32_eq.xyz ]]; then
    echo "No water32_eq.xyz — using init geometry from gromacs pack"
    python3 "$GMX_DIR/build_box.py"
    cp -f "$GMX_DIR/water32_init.xyz" water32_eq.xyz
    cp -f "$GMX_DIR/water32_init.cell" water32_eq.cell
  fi
  CELL_ABC="$(tr -s ' ' < water32_eq.cell)"
  export CELL_ABC COORD_FILE=water32_eq.xyz
  # Substitute ${CELL_ABC} / ${COORD_FILE} for CP2K
  sed -e "s|\${CELL_ABC}|${CELL_ABC}|g" -e "s|\${COORD_FILE}|${COORD_FILE}|g" eq.inp > eq.run.inp
  echo "Running $bin eq.run.inp (set CP2K_DATA_DIR if basis/potentials missing)"
  run_cp2k "$bin" eq.run.inp eq.out
  echo "CP2K equilibration done → eq.out"
}

extract_last_xyz_frame() {
  local src="$1" dest="$2"
  python3 - "$src" "$dest" <<'PY'
import sys
from pathlib import Path
src, dest = Path(sys.argv[1]), Path(sys.argv[2])
lines = src.read_text().splitlines()
n = int(lines[0])
stride = n + 2
nframes = len(lines) // stride
if nframes < 1:
    raise SystemExit(f"no frames in {src}")
start = (nframes - 1) * stride
dest.write_text("\n".join(lines[start : start + stride]) + "\n")
print(f"Last frame {nframes}/{nframes} → {dest}")
PY
}

run_cp2k_prod() {
  local bin
  bin="$(find_cp2k)"
  cd "$CP2K_DIR"
  [[ -f water32_eq.xyz ]] || die "missing water32_eq.xyz (run gromacs or cp2k_eq first)"
  CELL_ABC="$(tr -s ' ' < water32_eq.cell)"
  # Prefer final eq MD frame (water32_eq-pos-1.xyz) over GROMACS start geometry
  COORD=water32_eq.xyz
  if [[ -f water32_prod_start.xyz ]]; then
    COORD=water32_prod_start.xyz
  elif [[ -f water32_eq-pos-1.xyz ]]; then
    extract_last_xyz_frame water32_eq-pos-1.xyz water32_prod_start.xyz
    COORD=water32_prod_start.xyz
  fi
  # Seed SCF restart wavefunction from eq if present (PROJECT water32_prod)
  if [[ -f water32_eq-RESTART.wfn ]]; then
    cp -f water32_eq-RESTART.wfn water32_prod-RESTART.wfn
  fi
  export CELL_ABC COORD_FILE="$COORD"
  sed -e "s|\${CELL_ABC}|${CELL_ABC}|g" -e "s|\${COORD_FILE}|${COORD_FILE}|g" prod.inp > prod.run.inp
  echo "Running $bin prod.run.inp coord=$COORD (10 ps production; MPI/CUDA via your CP2K build)"
  run_cp2k "$bin" prod.run.inp prod.out
  echo "CP2K production done → prod.out (then TRAVIS; see aimd/travis/README.md)"
}

case "$STAGE" in
  gromacs) run_gromacs ;;
  cp2k_eq) run_cp2k_eq ;;
  cp2k_prod) run_cp2k_prod ;;
  all)
    run_gromacs
    run_cp2k_eq
    run_cp2k_prod
    ;;
  *)
    echo "Usage: $0 <gromacs|cp2k_eq|cp2k_prod|all>"
    exit 1
    ;;
esac
