#!/usr/bin/env bash
# Sanity-check AIMD toolchain, then exec the user command.
set -euo pipefail

export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/opt/cp2k/data}"
# local_cuda first (GPU image), then CPU local; OpenMPI toolchain for mpirun
export PATH="/opt/cp2k/exe/local_cuda:/opt/cp2k/exe/local:/opt/cp2k/tools/toolchain/install/openmpi-5.0.5/bin:/usr/local/bin:/root/.local/bin:${PATH}"
export OMPI_ALLOW_RUN_AS_ROOT="${OMPI_ALLOW_RUN_AS_ROOT:-1}"
export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="${OMPI_ALLOW_RUN_AS_ROOT_CONFIRM:-1}"

echo "=== water-raman-theory AIMD container ==="
echo "CP2K_DATA_DIR=${CP2K_DATA_DIR}"
echo "OMP_NUM_THREADS=${OMP_NUM_THREADS:-unset}"

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "ERROR: missing required command: $1" >&2
    exit 1
  fi
}

need gmx
need travis
need python3
need uv

if command -v cp2k.psmp >/dev/null 2>&1; then
  CP2K_BIN=cp2k.psmp
elif command -v cp2k >/dev/null 2>&1; then
  CP2K_BIN=cp2k
else
  echo "ERROR: CP2K binary not found" >&2
  exit 1
fi

echo -n "gmx:    "; gmx --version 2>&1 | head -1
echo -n "cp2k:   "; "$CP2K_BIN" --version 2>&1 | head -1 || echo "$CP2K_BIN present"
echo -n "travis: "; command -v travis
echo -n "uv:     "; uv --version

if [[ ! -f "${CP2K_DATA_DIR}/GTH_POTENTIALS" ]]; then
  echo "WARNING: ${CP2K_DATA_DIR}/GTH_POTENTIALS not found — CP2K runs may fail" >&2
fi

# If the project is mounted, ensure venv deps and put them on PATH
# so python3/gromacs helpers see numpy etc. (not only `uv run`).
if [[ -f /work/water-raman-theory/pyproject.toml ]]; then
  cd /work/water-raman-theory
  if [[ ! -x .venv/bin/python ]]; then
    echo "uv sync (first run)…"
    uv sync --all-extras
  fi
  export PATH="/work/water-raman-theory/.venv/bin:${PATH}"
fi

exec "$@"
