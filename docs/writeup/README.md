# Water Raman: monomer DFT and liquid AIMD vs spectrometer-lab

Draft manuscript comparing two theory arms to the published DIY LS 55
distilled-water Raman series from
[spectrometer-lab](https://github.com/fractalclockwork/spectrometer-lab).

## Abstract

An open workflow starts from distilled-water Raman on a PerkinElmer LS 55
(series `20261103-1629`, Ex 350 nm) and builds a Raman theory path without
empirical frequency scales or ad hoc liquid shifts. Gas-phase DFT (PySCF
B3LYP/def2-SVP) yields monomer Stokes sticks; liquid water uses GROMACS →
CP2K BLYP-D3 → TRAVIS polarizability autocorrelation. Run `20261118T035557Z`
(32 H₂O, stride-8 collect) places the AIMD O–H band max at **396.05 nm** versus
lab technical mean **395.20 nm** (\|Δ\| **0.85 nm**). The unscaled monomer remains
at **403.55 nm** (\|Δ\| **8.35 nm**) — expected gas–liquid offset, not a failed fit.

| Arm | Method | Role |
|-----|--------|------|
| Monomer | PySCF B3LYP/def2-SVP raw harmonic | Educational gas-phase Raman path |
| Liquid | CP2K AIMD + TRAVIS (32 H₂O) | Liquid Raman match (run `20261118T035557Z`) |

| Document | Content |
|----------|---------|
| [methods.md](methods.md) | Lab, monomer DFT, Stokes map, liquid AIMD |
| [results.md](results.md) | Lab aggregates, frequencies, three-way metrics, ranking |
| [discussion.md](discussion.md) | Gas vs liquid, fixture limits, conclusions, references |

Longer advisor narrative (glossary, astronomy motivation, proposed next steps):
[`docs/advisor-report.md`](../advisor-report.md).

## Reproduce

### Monomer

```bash
uv sync --all-extras
uv run python scripts/fetch_lab_data.py
uv run python scripts/run_water_dft.py
uv run python scripts/compare_to_lab.py
```

### Liquid AIMD Stokes + three-way compare

Requires a finished TRAVIS Raman CSV (science collect: `aimd/travis/spectrum_raman.csv`
from run `20261118T035557Z`, or the fixture for a smoke path):

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv aimd/travis/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```
