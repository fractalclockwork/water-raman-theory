# Results

Artifacts: `data/theory/water_dft_result.json`, `data/theory/comparison.json`,
`data/theory/comparison_liquid.json`, `data/figures/water_raman_theory_vs_lab.png`,
`data/figures/water_raman_monomer_aimd_lab.png`.

Frequencies are **raw** B3LYP/def2-SVP harmonics (no empirical scale or liquid shift).

## Harmonic frequencies (B3LYP/def2-SVP)

| Mode | \(\tilde\nu\) / cm⁻¹ | Rel. Raman activity | Stokes Em @ Ex 350 nm |
|------|---------------------:|--------------------:|----------------------:|
| Bend | 1638.7 | 0.09 | 371.3 nm (outside lab window) |
| Sym. stretch | 3791.5 | 1.00 | 403.6 nm |
| Asym. stretch | 3886.6 | 0.49 | 405.1 nm |

No imaginary frequencies after optimization. Both stretches fall in the expected
gas-phase harmonic O–H region (~3000–4000 cm⁻¹).

## Lab series `20261103-1629`

Aggregate peak statistics (annotated local max near guide 397 nm; from
spectrometer-lab baseline):

| Set | n | Peak (nm) | Δ from 397 (nm) | Absolute-peak SNR |
|-----|--:|----------:|----------------:|------------------:|
| Sanity | 1 | 394.0 | -3.0 | ~104 |
| Technical | 5 | 395.2 ± 1.1 | -1.8 ± 1.1 | ~117 ± 29 |
| Reseat | 5 | 394.0 ± 3.7 | -3.0 ± 3.7 | ~129 ± 22 |
| Calibration (tech + reseat) | 10 | 394.6 ± 2.7 | -2.4 ± 2.7 | ~123 ± 25 |

| Quantity | Value | Source |
|----------|------:|--------|
| Technical peak mean | 395.2 nm | This experiment (spectrometer-lab) |
| Stokes shift (from Ex 350 nm) | 3267.8 cm⁻¹ | Stokes map from lab peak |
| Guide | 397 nm | LS 55 / spectrometer-lab (~3400 cm⁻¹ guide; exact Stokes map of Em 397 nm is **3382.5 cm⁻¹**) |

Absolute-peak SNR (~123) is ~4× below the factory water-Raman 500:1 claim —
expected for the DIY fixture. Reseat intensity is unstable; wavelength on good
seats is the comparison quantity.

## Theory vs lab and guide (raw stretch)

Raman-weighted stretch (symmetric stretch) vs technical mean and guide:

| Metric | Value |
|--------|------:|
| Theory Em | 403.55 nm |
| Lab Em | 395.20 nm |
| Guide Em | 397.00 nm |
| \|Δ\| vs lab | 8.35 nm |
| \|Δ\| vs guide | 6.55 nm |
| \|ΔStokes\| vs lab | 523.7 cm⁻¹ |

The theory stick sits longward of the lab hump and guide because the gas-phase
harmonic stretch is hundreds of cm⁻¹ above the liquid O–H band. That offset is
reported, not removed by post-processing.

## Overlay (monomer)

Figure `data/figures/water_raman_theory_vs_lab.png` shows the normalized lab
continuum residual (technical mean) against the broadened raw DFT Stokes spectrum,
with guide and lab-peak markers. Broadening FWHM = 10 nm (lab Em slit).

## Monomer vs AIMD vs lab

Liquid arm: CP2K+TRAVIS on real trajectory (run `20261118T035557Z`). Artifacts:

- `data/theory/aimd_raman_stokes.json`
- `data/theory/comparison_liquid.json`
- `data/figures/water_raman_monomer_aimd_lab.png`

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv aimd/travis/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

AIMD O–H band maximum is compared to lab peak and guide without scaling; monomer
remains the gas-phase harmonic reference.

| Arm | Em @ Ex 350 nm | \|Δ\| vs lab | \|Δ\| vs guide |
|-----|---------------:|-------------:|---------------:|
| Lab (`20261103-1629`) | 395.20 nm | — | — |
| AIMD TRAVIS stride 8 | **396.05 nm** (3322.1 cm⁻¹) | **0.85 nm** | **0.95 nm** |
| Guide | 397.00 nm | — | — |
| Monomer B3LYP/def2-SVP | 403.55 nm | 8.35 nm | 6.55 nm |

`oh_window_hit: true` (Nyquist 4168.5 cm⁻¹ ≈ 4169 cm⁻¹).

### System-envelope AIMD run (`20261118T035557Z`)

Full GROMACS (1 ns NVT) + CUDA CP2K on the dual-socket host with RTX 5060 Ti
(`water-raman-theory-aimd:2024.3-cuda`). **Eq, prod, field `xp` (stride 8), and TRAVIS
`raman` are done.** Real CSV: `aimd/travis/spectrum_raman.csv` (unpolarized H₂O).
See [`docs/runs/20261118T035557Z_water32_aimd.md`](../runs/20261118T035557Z_water32_aimd.md).

**Nyquist:** stride-20 (10 fs) collect is archived (`oh_window_hit=false`; do not
cite). **Stride-8 (4 fs, Nyquist 4168.5 cm⁻¹)** is the science collect.

| Phase | Wall time | State |
|-------|----------:|--------|
| GROMACS 1 ns NVT | ~35 s | Done |
| CP2K eq (2000 steps / 1 ps) | ~12.8 h | Done |
| CP2K prod (20000 steps / 10 ps + Wannier) | ~120.4 h | Done |
| TRAVIS `pol` stride 8 (2501 frames) | minutes | Done |
| CP2K field `xp` REFTRAJ (stride 8) | ~10.9 h | Done |
| TRAVIS Raman → Stokes/compare | minutes | Done |
| **Clean e2e AIMD envelope** | **~145 h ≈ 6 days** | **Done** |

## Model ranking

| Criterion | Winner | Why |
|-----------|--------|-----|
| Fastest Raman path | PySCF monomer | Minutes on a laptop; AIMD ~6 days on this GPU host |
| Most accurate vs lab Raman Em | AIMD (CP2K+TRAVIS) | \|Δ\| **0.85 nm** vs monomer **8.35 nm** |
| Best cheap gas-phase Raman | PySCF B3LYP/def2-SVP | Correct Raman observable; expected gas–liquid offset |

Cost is almost entirely CP2K (prod ≫ field ≫ eq). Lab ingest, TRAVIS, and
Python Stokes/compare are negligible once answer files are correct.
