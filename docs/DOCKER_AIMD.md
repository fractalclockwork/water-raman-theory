# Docker AIMD image (GROMACS + CP2K + TRAVIS)

Educational end-to-end image for the 32-water liquid Raman pipeline. No host
install of GROMACS/CP2K/TRAVIS is required.

## Prerequisites

- Docker 24+ (Compose v2)
- ≈8–16 GB RAM recommended for 32-water CP2K; more cores help via `OMP_NUM_THREADS`
- Disk: base CP2K image plus layers is several GB; allow ≈10 GB free for build + cache

**v1 is CPU only** (OpenMP + MPI). CUDA tags are out of scope for this image.

## Pinned versions

| Component | Source | Pin |
|-----------|--------|-----|
| CP2K | Official Hub [`cp2k/cp2k:2024.3`](https://hub.docker.com/r/cp2k/cp2k) | image tag `2024.3` (git:6712648) |
| GROMACS | Ubuntu 22.04 (`jammy`) package `gromacs` | `2021.4-2` (build of this image) |
| TRAVIS | Ubuntu package `travis` (GPL; same analyzer as upstream) | `210521-1` (build of this image) |
| Python tooling | `uv` + this repo’s `pyproject.toml` | synced on first container start |

Rebuild prints `GROMACS_PKG=…`, `TRAVIS_PKG=…`, `CP2K_IMAGE=cp2k/cp2k:2024.3` in the Dockerfile layer.

## Build & run

From the repository root:

```bash
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml run --rm aimd ./scripts/docker_e2e.sh smoke
docker compose -f docker/docker-compose.yml run --rm aimd ./scripts/docker_e2e.sh full
docker compose -f docker/docker-compose.yml run --rm aimd bash

# CUDA / system-envelope (RTX etc.): build GPU image, then full AIMD + run logging
docker compose -f docker/docker-compose.yml --profile cuda build aimd-cuda
docker compose -f docker/docker-compose.yml --profile cuda run --rm \
  -e AIMD_MPI_RANKS=4 -e AIMD_OMP_THREADS=6 \
  aimd-cuda ./scripts/run_aimd_system.sh
```

Compose mounts the repo at `/work/water-raman-theory`, sets `CP2K_DATA_DIR=/opt/cp2k/data`,
and uses `shm_size: 2gb` for MPI/OpenMP. Override threads:

```bash
OMP_NUM_THREADS=8 docker compose -f docker/docker-compose.yml run --rm aimd \
  ./scripts/docker_e2e.sh smoke
```

## Modes

| Mode | Behavior |
|------|----------|
| `smoke` | TRAVIS/Nyquist preflight → short GROMACS NVT (≈20 ps) → short CP2K eq (≈50 steps) → fixture TRAVIS CSV → Stokes → three-way compare |
| `full` | GROMACS → CP2K eq → CP2K 10 ps prod → TRAVIS Raman (see below) → Stokes/compare |
| `shell` / default `bash` | Interactive container with toolchain on `PATH` |

`smoke` is meant to finish without overnight AIMD. Host-only TRAVIS checks
(answers, stride ≤8, CSV glob, frozen envelope):

```bash
uv run python scripts/aimd_travis_smoke.py --verify-envelope
```

`full` production is an **educational overnight** run on a laptop/workstation
CPU; longer trajectories are literature practice — report the 10 ps limit
(`docs/AIMD_LIQUID_RAMAN.md`). Water science envelope is frozen at
`20261118T035557Z` ([`docs/runs/REFERENCE.md`](runs/REFERENCE.md)).

## TRAVIS Raman

TRAVIS spectroscopy is interactive. After `full` AIMD:

- Follow [`aimd/travis/raman_batch.md`](../aimd/travis/raman_batch.md)
- Optional template: `expect aimd/travis/raman.expect` (calibrate prompts)
- Place `spectrum_raman.csv` under `aimd/travis/`, then re-run Stokes/compare

If no spectrum CSV exists yet, `docker_e2e.sh full` still finishes Stokes/compare
with the fixture CSV so post-process wiring is verified. Fixture results are not
publication AIMD Raman.

## Image contents (sanity)

Entrypoint checks `gmx`, `cp2k.psmp` (or `cp2k`), `travis`, and `uv`, and prints versions.

## Related docs

- [`AIMD_LIQUID_RAMAN.md`](AIMD_LIQUID_RAMAN.md) — method parameters
- [`aimd/travis/raman_batch.md`](../aimd/travis/raman_batch.md) — TRAVIS batch notes
