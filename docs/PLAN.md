# Water Raman Theory Workflow Plan

## Approach

- **Engine:** PySCF only — no custom SCF/DFT/Raman kernel.
- **Packaging:** `uv` + `pyproject.toml`.
- **Science target:** Distilled-water Raman from spectrometer-lab series `20261103-1629`
  (Ex `350 nm`, Em peak ~`395 nm` ≈ ~`3400 cm⁻¹` O–H stretch).
- **Method baseline:** B3LYP / def2-SVP gas-phase H₂O → optimize → harmonic frequencies
  + Raman activities → Stokes map to Em nm.
- **Liquid arm:** CP2K AIMD + TRAVIS polarizability autocorrelation (32 H₂O) →
  Stokes Em spectrum → three-way compare vs monomer and lab.
- **CNDO:** moved to sibling [`../cndo-vibrational-analysis`](../cndo-vibrational-analysis);
  IR pedagogical baseline only — not part of this Raman match.

## Directory layout

See repository root. Key packages live under `src/water_raman_theory/`:

| Package | Role |
|---------|------|
| `compute/` | PySCF optimize / frequency / Raman wrappers |
| `convert/` | cm⁻¹ ↔ Stokes Em(nm) at Ex |
| `compare/` | metrics + overlay plots (monomer and three-way) |
| `io/` | load lab CSV/JSON; write theory artifacts |
| `aimd/` | TRAVIS CSV → Stokes helpers |

## Phases

| Phase | Description | Status |
|------:|-------------|--------|
| 0 | Scaffold (this tree, config, docs) | **Done** |
| 1 | Lab ingest (`scripts/fetch_lab_data.py`) | **Done** |
| 2 | Theory compute (`scripts/run_water_dft.py`) | **Done** |
| 3 | Spectral bridge + comparison (`scripts/compare_to_lab.py`) | **Done** |
| 3b | Liquid AIMD + TRAVIS + three-way compare | **Done** (run `20261118T035557Z`, stride-8) |
| 3c | Freeze water envelope + TRAVIS/Nyquist smoke | **Done** ([`docs/runs/REFERENCE.md`](runs/REFERENCE.md), `scripts/aimd_travis_smoke.py`) |
| 4 | Writeup (`docs/writeup/`) | **Draft complete** (dual-arm; advisor narrative remains in `docs/advisor-report.md`) |

## Success criteria

- [x] One-command path from clean checkout to theory–lab overlay figure (monomer).
- [x] Theory Em sticks include an O–H stretch near the lab guide (~`397 nm`).
- [x] Writeup states gas-phase vs liquid discrepancy honestly.
- [x] Liquid AIMD O–H band compared to lab without empirical scale (Δ ≈ 0.85 nm).
- [x] Water envelope frozen; TRAVIS smoke catches stride/Nyquist/answer bugs before multi-day AIMD.

## On hold

- Next liquid molecule (**NH₃**) — deferred until smoke path is used for any new collect.
