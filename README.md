# water-raman-theory

Open-source workflow comparing **water Raman** theory to the published
**spectrometer-lab** series (`20261103-1629`, Ex 350 nm):

| Arm | Method | Role |
|-----|--------|------|
| Monomer | PySCF B3LYP/def2-SVP raw harmonic | Educational **gas-phase** Raman path |
| Liquid | **CP2K AIMD + TRAVIS** (32 H₂O) | Established **liquid** Raman match |

**Policy:** every numeric choice must be justified by experiment or literature
(`docs/THEORY.md`, `docs/AIMD_LIQUID_RAMAN.md`). No empirical frequency scale or
liquid shift is applied.

Related: pedagogical CNDO/2 IR harmonics live in a separate
`cndo-vibrational-analysis` repo (not yet published; not part of this Raman match).

## Setup

```bash
uv sync --all-extras
```

For liquid AIMD: install **GROMACS**, **CP2K**, and **TRAVIS** (all open source),
or use the Docker image — [`docs/DOCKER_AIMD.md`](docs/DOCKER_AIMD.md).
Method details: [`docs/AIMD_LIQUID_RAMAN.md`](docs/AIMD_LIQUID_RAMAN.md).

```bash
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml run --rm aimd ./scripts/docker_e2e.sh smoke
```

## Reproduce

### Monomer (PySCF)

```bash
uv run python scripts/fetch_lab_data.py
uv run python scripts/run_water_dft.py
uv run python scripts/compare_to_lab.py
```

### Liquid AIMD + three-way compare

```bash
./scripts/run_aimd_pipeline.sh gromacs    # needs gmx
./scripts/run_aimd_pipeline.sh cp2k_eq     # needs cp2k
./scripts/run_aimd_pipeline.sh cp2k_prod
# TRAVIS two-pass Raman → spectrum CSV (aimd/travis/README.md)
uv run python scripts/travis_raman_to_stokes.py --travis-csv path/to/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

Frozen water envelope: run `20261118T035557Z` ([`docs/runs/REFERENCE.md`](docs/runs/REFERENCE.md)).

TRAVIS / Nyquist smoke (no overnight AIMD; answers, stride ≤8, CSV glob):

```bash
uv run python scripts/aimd_travis_smoke.py --verify-envelope
```

Fixture Stokes/compare without CP2K:

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv tests/fixtures/travis_raman_oh_stretch.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

## Outputs

| Path | Contents |
|------|----------|
| `data/theory/water_dft_result.json` | Monomer frequencies + Raman activities |
| `data/theory/comparison.json` | Monomer vs lab + guide |
| `data/theory/aimd_raman_stokes.json` | AIMD/TRAVIS Stokes Em spectrum |
| `data/theory/comparison_liquid.json` | Monomer vs AIMD vs lab |
| `data/figures/water_raman_monomer_aimd_lab.png` | Three-way overlay |

## Tests

```bash
uv run pytest -q
```

## Docs

- [`docs/advisor-report.md`](docs/advisor-report.md) — advisor narrative (lab → theory → AIMD; Markdown → PDF)
- [`docs/DOCKER_AIMD.md`](docs/DOCKER_AIMD.md) — Docker GROMACS + CP2K + TRAVIS e2e
- [`docs/AIMD_LIQUID_RAMAN.md`](docs/AIMD_LIQUID_RAMAN.md) — liquid AIMD method
- [`docs/THEORY.md`](docs/THEORY.md) — Stokes math; justification rules
- [`docs/writeup/`](docs/writeup/) — manuscript draft

Lab: [fractalclockwork/spectrometer-lab](https://github.com/fractalclockwork/spectrometer-lab).

## License

MIT — see [`LICENSE`](LICENSE).
