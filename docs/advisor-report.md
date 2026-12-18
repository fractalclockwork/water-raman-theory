---
title: "Water Raman from Lab Bench to Model Spectra"
author: "water-raman-theory"
date: "November 2026"
---

# Water Raman from Lab Bench to Model Spectra

**water-raman-theory** · November 2026

## Abstract

The goal is to **understand** a distilled-water Raman measurement on a
PerkinElmer LS 55 (spectrometer-lab series `20261103-1629`, Ex 350 nm) through
transparent simulation — not only to reproduce the band, but to see **why** a
model matches and **which modeling choice dominates residual error**. Dual arms
(gas-phase PySCF B3LYP/def2-SVP monomer vs liquid GROMACS → CP2K BLYP-D3
→ TRAVIS) are kept distinct, with no empirical frequency scales. The
monomer misses liquid hydrogen bonding and sits ≈8.35 nm from the lab peak; AIMD
run `20261118T035557Z` (stride-8) places the O–H max at **396.05 nm** versus lab
**395.20 nm** (\|Δ\| **0.85 nm**), isolating the dominant error as the absent
H-bond network in the gas-phase arm. Finer attribution of the remaining 0.85 nm
is an open analysis target.

This draft includes **proposed priorities for discussion** (methods, residual
error attribution, and longer-term astronomy expansions) for Physics, Chemistry,
Math, and Astronomy advisors — please push back where your expertise disagrees.

Related (separate repo): pedagogical CNDO/2 IR harmonics live in
`cndo-vibrational-analysis` (not yet published) and are **not**
part of this lab Raman match.

## Background

Vibrational spectroscopy connects nuclear motion to laboratory and remote
observables. Near a local energy minimum the Hessian of the potential yields
harmonic wavenumbers; Raman intensities require polarizability response, while
IR intensities require the dipole derivative. A fluorescence spectrometer can
record Raman Stokes emission when the emission monochromator is scanned relative
to a fixed excitation wavelength. For excitation wavelength
$\lambda_{\mathrm{ex}}$ (nm) and Stokes shift $\Delta\tilde{\nu}$ (cm⁻¹),

```math
\frac{1}{\lambda_{\mathrm{em}}} = \frac{1}{\lambda_{\mathrm{ex}}} - \frac{\Delta\tilde\nu}{10^{7}}.
```

At Ex 350 nm, a 3400 cm⁻¹ O-H shift maps to Em ≈397.3 nm — the LS 55
water-Raman guide used in spectrometer-lab.

Liquid water's O-H Raman band is broad and red-shifted by hydrogen bonding
relative to a gas-phase monomer. Matching the lab therefore requires keeping
**gas-phase DFT** and **liquid AIMD** arms distinct, and reporting disagreements
rather than absorbing them into hidden corrections (`docs/THEORY.md`).

## Glossary

Plain-language definitions for a mixed Physics / Chemistry / Math / Astronomy
audience. Methods details appear later; this section only fixes vocabulary.

### Modeling and spectroscopy terms

| Term | Meaning |
|------|---------|
| **AIMD** | Ab initio molecular dynamics: atoms move in time using forces from a quantum calculation of the electrons (here DFT), not from a classical force field alone. |
| **CP2K** | Open-source software for periodic DFT (its Quickstep engine). Used to run the liquid-water AIMD trajectory. |
| **TRAVIS** | Trajectory analysis program. Here it turns the AIMD run into a Raman spectrum via polarizability fluctuations over time. |
| **DFT** | Density functional theory — a standard approximate quantum method for electrons. Used for the gas-phase water monomer (PySCF) and for liquid AIMD (CP2K). |
| **B3LYP** | A common DFT "functional" (recipe for the electron energy). Used for the gas-phase H₂O (water) monomer Raman calculation. |
| **Basis set / def2-SVP** | The set of atomic-centered functions used to build molecular orbitals. def2-SVP is the compact basis used with B3LYP for that monomer. |
| **SCF** | Self-consistent field: iterate guess orbitals and the mean-field potential until the electronic energy stops changing. |
| **Raman vs IR** | Two vibrational spectroscopies. **Raman** responds to how polarizability changes with vibration; **IR** responds to the dipole. This lab measurement is Raman. |
| **Stokes shift / Em** | Raman light appears at longer wavelength than the laser (excitation). Em is the emission wavelength on the spectrometer; the Stokes shift in cm⁻¹ maps to Em via the formula in Background. |
| **Hessian / harmonic frequency** | Matrix of second energy derivatives vs nuclear displacements. After mass-weighting, eigenvalues become harmonic vibrational wavenumbers (cm⁻¹). |
| **Nyquist (TRAVIS)** | Highest vibrational wavenumber that can be resolved given the polarizability sampling interval Δt. O–H (≈2800–3800 cm⁻¹) needs $\Delta t \lesssim 4$--5 fs on this trajectory. |
| **GROMACS** | Classical molecular-dynamics program. Used only to pack and pre-equilibrate the liquid water box before expensive AIMD. |
| **PySCF** | Python quantum-chemistry library used for the gas-phase H₂O (water) DFT optimize / frequency / Raman path. |

### Molecules with results in this report

| Formula | Common name |
|---------|-------------|
| H₂O | water |

Only liquid/gas **water** is computed and compared to lab here. Other formulas
named under *From lab to sky* or Future Work are proposed or on hold — not
results claimed in this report.

## Motivation

The primary goal is to **understand the lab result through simulation**. The
measured feature is a liquid O–H stretch near Em ≈397 nm at Ex 350 nm. We ask:
what physics must a model include to place that band correctly, and when the
match is imperfect, **which simulation feature carries the most error**?

A gas-phase harmonic monomer cannot model the H-bond network that shapes the
liquid band. Comparing it side-by-side with liquid AIMD (polarizability / Stokes),
without empirical frequency scales, turns a spectrum overlay into an error
budget: the monomer–lab gap isolates missing condensed-phase physics; the
smaller AIMD–lab residual is what remains to attribute (cell size, trajectory
length, functional/basis, TRAVIS sampling, lab peak scatter). Every numeric
choice is justified by this experiment or cited literature (`docs/THEORY.md`).

### From lab to sky (secondary context)

Shared method culture across Physics, Chemistry, and Astronomy (wavelength
↔ wavenumber; model versus observation without silent fudge factors)
matters eventually, but this report's quantitative claim is **Earth-lab liquid
H₂O Raman** only — not atmospheric retrievals.

**Already in the present pipeline:** H₂O has gas-phase DFT Raman and a
**frozen** liquid AIMD envelope (run `20261118T035557Z`). Species below marked
*proposed* are exploration targets — not results claimed here.

| Environment | Candidate molecules | Why interesting |
|-------------|---------------------|-----------------|
| Earth / lab analog | H₂O (water, **current**), CO₂ (carbon dioxide)*, N₂ (nitrogen), O₂ (oxygen)* | Ground-truth spectroscopy; same culture as remote sensing |
| Jupiter / ice giants | H₂ (hydrogen), CH₄ (methane)*, NH₃ (ammonia), H₂S (hydrogen sulfide)*, PH₃ (phosphine)* | Giant-planet atmospheric bands; H₂-rich continuum context |
| Brown dwarfs / hot Jupiters | H₂O (water), CH₄ (methane)*, NH₃ (ammonia), CO (carbon monoxide)*, CO₂ (carbon dioxide)*, HCN (hydrogen cyanide), C₂H₂ (acetylene)* | Dominant NIR opacity carriers (H₂O across much of T; CH₄/NH₃ cooler; CO warmer) |
| Cool stellar atmospheres | H₂O (water), CO (carbon monoxide)*; TiO (titanium monoxide)*, VO (vanadium monoxide)* (longer-term) | Molecular bands in cool stars; Ti/V oxides need heavier-atom methods |

\*Proposed next — not yet run as liquid AIMD in this repository.

Opacity and atmosphere literature routinely centers H₂O (water), CH₄ (methane),
NH₃ (ammonia), and CO (carbon monoxide) for brown-dwarf and giant-planet
modeling; high-pressure / high-density regimes remain an active limitation in
published mean-opacity tables (non-ideal gas and broadening uncertainties grow
with depth).

## Objectives

1. Ingest and summarize the published spectrometer-lab water-Raman series
   `20261103-1629` (Ex 350 nm, Em 380-420 nm) — the observation to understand.
2. Compute gas-phase H₂O Raman with PySCF (B3LYP/def2-SVP): optimize, harmonic
   frequencies, polarizability derivatives, Stokes map to Em.
3. Run liquid AIMD Raman via GROMACS -> CP2K (BLYP-D3, 32 H₂O) -> TRAVIS, then
   Stokes-map for three-way comparison to lab and monomer.
4. Refuse unjustified empirical frequency scales; report offsets honestly.
5. Attribute disagreement to simulation features: rank which arm/choice dominates
   error versus lab (done for monomer vs AIMD; open for the AIMD residual).

## Process / workflow

```mermaid
flowchart LR
  lab[Lab_LS55] --> compare[Stokes_compare]
  pyscf[PySCF_monomer] --> compare
  gmx[GROMACS] --> eq[CP2K_eq]
  eq --> prod[CP2K_prod_Wannier]
  prod --> pol[TRAVIS_pol_s8]
  pol --> field[CP2K_field_xp]
  field --> raman[TRAVIS_raman]
  raman --> compare
```

Stages as implemented:

1. **Lab ingest** — fetch spectrometer-lab series `20261103-1629`; technical mean Em is the Raman target.
2. **Gas-phase DFT monomer** — PySCF B3LYP/def2-SVP optimize → frequencies → Raman activities → Stokes @ Ex 350 nm.
3. **Liquid AIMD envelope** — GROMACS 1 ns NVT → CP2K eq (1 ps) → CP2K prod (10 ps, Wannier) → TRAVIS `pol` → CP2K finite-field `xp` REFTRAJ → TRAVIS Raman → Stokes/compare.
4. **Integrity** (`docs/THEORY.md`) — no empirical frequency scale; gas and liquid arms stay distinct; disagreements reported.

**Process lesson:** a stride-20 (10 fs) field collect finished the pipeline but Nyquist (≈1668 cm⁻¹) cannot cover liquid O–H (≈2800–3800 cm⁻¹). That collect is archived and must not be cited. The science result uses **stride 8 / 4 fs** (Nyquist ≈4169 cm⁻¹). Full run log: `docs/runs/20261118T035557Z_water32_aimd.md`.

## Methodology

### Laboratory measurement (spectrometer-lab)

Distilled-water Raman was acquired on a PerkinElmer LS 55 with a DIY square-bore
cuvette fixture (Gate D still open). Procedure and baseline assessment live in
spectrometer-lab
([experiment](https://github.com/fractalclockwork/spectrometer-lab/blob/main/docs/experiments/water-raman.md),
[baseline](https://github.com/fractalclockwork/spectrometer-lab/blob/main/docs/assessment/water-raman-baseline.md)).
Published series artifacts are mirrored under `data/lab/water-raman/20261103-1629/`.

| Parameter | Value |
|-----------|------:|
| Excitation | 350.0 nm |
| Emission window | 380-420 nm |
| Slits | 10 nm |
| Step / speed | 2.0 nm / 120 nm/min |
| Guide peak | 397 nm (≈3400 cm⁻¹ O-H) |
| Sample | Distilled water, UV quartz cuvette |
| Series | `20261103-1629` (1 sanity + 5 technical + 5 reseat) |

Blank-corrected technical replicates are the primary theory target. Peak
**wavelength** is the robust observable; absolute intensity and SNR are fixture-
limited and are not used as theory targets.

### Gas-phase DFT Raman (PySCF)

| Setting | Value |
|---------|-------|
| Functional | B3LYP |
| Basis | def2-SVP |
| Geometry | Optimized (geomeTRIC) |
| Frequencies | Analytic Hessian, raw harmonic (no empirical scale) |
| Raman | Finite-field polarizability derivatives along normal modes |

Stokes sticks are Gaussian-broadened (FWHM 10 nm, matching the lab Em slit) for
overlay visualization only — not a fitted liquid lineshape.

### Liquid AIMD + TRAVIS

| Parameter | Value |
|-----------|------:|
| N(H₂O) | 32 |
| T | 300 K |
| Pre-eq | SPC/E GROMACS >=1 ns NVT |
| AIMD | CP2K Quickstep, BLYP-D3, DZVP-MOLOPT-SR-GTH, 400 Ry |
| Timestep | 0.5 fs |
| Production | 10 ps after short AIMD equilibration (tractability choice) |
| Raman collect | Stride 8 → Δt 4 fs, 2501 frames, Nyquist ≈4169 cm⁻¹ |
| Raman | TRAVIS Wannier + finite-field polarizability autocorrelation (X+ field; ACF 2048) |

Details and justifications: `docs/AIMD_LIQUID_RAMAN.md`.

## Results

### Spectrometer-lab measurements

Aggregate peak statistics from the published baseline (annotated local max near
guide 397 nm):

| Set | n | Peak (nm) | Δ from 397 (nm) | Absolute-peak SNR |
|-----|--:|----------:|----------------:|------------------:|
| Sanity | 1 | 394.0 | -3.0 | ≈104 |
| Technical | 5 | 395.2 ± 1.1 | -1.8 ± 1.1 | ≈117 ± 29 |
| Reseat | 5 | 394.0 ± 3.7 | -3.0 ± 3.7 | ≈129 ± 22 |
| Calibration (tech + reseat) | 10 | 394.6 ± 2.7 | -2.4 ± 2.7 | ≈123 ± 25 |

Technical mean Em **395.2 nm** corresponds to Stokes shift **3267.8 cm⁻¹** at
Ex 350 nm. Absolute-peak SNR (≈123) is about 4x below the factory water-Raman
500:1 claim — expected for the DIY fixture. Reseat intensity is unstable;
wavelength on good seats remains the comparison quantity.

<!-- pagebreak -->

![Good technical residual (left) vs weak reseat (right). Wavelength stays near the guide; contrast collapses when seating is poor. Source: spectrometer-lab assessment.](advisor-report/figures/20261103-1629-hump-compare.png)

![Undisturbed seats reproduce a broad residual O-H band peaking just short of the 397 nm guide.](advisor-report/figures/20261103-1629-technical-residuals.png)

![Example zoomed technical acquisition (163033).](advisor-report/figures/water-raman-20261103-163033-zoom.png)

### Gas-phase DFT monomer (B3LYP/def2-SVP)

| Mode | ν̃ (cm⁻¹) | Rel. Raman activity | Stokes Em @ Ex 350 nm |
|------|----------:|--------------------:|----------------------:|
| Bend | 1638.7 | 0.09 | 371.3 nm (outside lab window) |
| Sym. stretch | 3791.5 | 1.00 | 403.6 nm |
| Asym. stretch | 3886.6 | 0.49 | 405.1 nm |

No imaginary frequencies. Raman-weighted stretch vs lab and guide:

| Metric | Value |
|--------|------:|
| Theory Em (sym. stretch) | 403.55 nm |
| Lab Em (technical mean) | 395.20 nm |
| Guide Em | 397.00 nm |
| \|Δ\| vs lab | 8.35 nm |
| \|Δ\| vs guide | 6.55 nm |
| \|ΔStokes\| vs lab | 523.7 cm⁻¹ |

The gas-phase harmonic stretch sits longward of the liquid band by hundreds of
cm⁻¹. That offset is reported, not removed by post-processing.

<!-- pagebreak -->

![Monomer DFT Stokes overlay on spectrometer-lab technical mean. No empirical frequency scale applied.](../data/figures/water_raman_theory_vs_lab.png)

### Liquid AIMD (run `20261118T035557Z`) — complete

| Phase | Wall time | State |
|-------|----------:|--------|
| GROMACS 1 ns NVT | ≈35 s | Done |
| CP2K eq (2000 steps / 1 ps) | ≈12.8 h (46197 s) | Done |
| CP2K prod (20000 steps / 10 ps + Wannier) | ≈120.4 h (433339 s) | Done |
| TRAVIS `pol` stride 8 (2501 frames) | minutes | Done |
| CP2K field `xp` REFTRAJ (stride 8) | ≈10.9 h | Done |
| TRAVIS Raman → Stokes/compare | minutes | Done |
| **Clean e2e AIMD envelope** | **≈145 h ≈ 6 days** | **Done** |

| Resource | Prod / field |
|----------|-------------|
| MPI × OpenMP | 1 × 24 |
| GPU | NVIDIA GeForce RTX 5060 Ti |
| Host | 48 logical CPUs, ≈187 GiB RAM |
| Field rate (s8) | ≈15.7 s/frame |

Science CSV: `aimd/travis/spectrum_raman.csv` (unpolarized H₂O; ACF 2048).
Artifacts: `data/theory/comparison_liquid.json`,
`data/figures/water_raman_monomer_aimd_lab.png`.

| Arm | Observable | Em @ Ex 350 nm | \|Δ\| vs lab Em |
|-----|------------|---------------:|----------------:|
| Lab (`20261103-1629`) | Raman peak | 395.20 nm | — |
| **AIMD TRAVIS stride 8** | O–H band max 3322.1 cm⁻¹ | **396.05 nm** | **0.85 nm** |
| Guide | ≈3400 cm⁻¹ | 397.00 nm | — |
| Monomer B3LYP/def2-SVP | Sym. stretch 3791.5 cm⁻¹ | 403.55 nm | 8.35 nm |

`oh_window_hit: true` (Nyquist ≈4168.5 cm⁻¹). Monomer vs AIMD: ≈7.5 nm /
≈469 cm⁻¹ — expected gas harmonic versus H-bonded liquid red-shift. Stride-20
artifacts are archived and must not be cited.

<!-- pagebreak -->

![Three-way compare: lab technical mean, unscaled monomer Stokes, and real AIMD TRAVIS Raman (run 20261118T035557Z, stride 8).](../data/figures/water_raman_monomer_aimd_lab.png)

### Model ranking and error attribution

| Criterion | Winner | Why |
|-----------|--------|-----|
| **Fastest Raman path** | PySCF monomer | Minutes on a laptop; AIMD ≈6 days on this GPU host |
| **Most accurate vs lab Raman Em** | AIMD (CP2K+TRAVIS) | \|Δ\| **0.85 nm** vs monomer **8.35 nm** |
| **Largest identified error source** | Gas-phase harmonic monomer | Missing liquid H-bond network; ≈8.35 nm / ≈524 cm⁻¹ vs lab |
| **Best cheap gas-phase Raman** | PySCF B3LYP/def2-SVP | Correct Raman observable; expected gas–liquid offset, not a failed fit |

Cost is almost entirely CP2K (prod ≫ field ≫ eq). Lab ingest, TRAVIS interactive
passes, and Python Stokes/compare are negligible once answer files are correct.

The dual-arm compare already answers the main ``why'': liquid polarizability
dynamics recover the lab Em; a gas harmonic stretch does not. The remaining
AIMD–lab **0.85 nm** is not yet partitioned among finite cell (32 H₂O),
10 ps production, BLYP-D3 / basis, TRAVIS ACF depth, or lab peak scatter
(technical ±1.1 nm) — that attribution is future analysis, not claimed done.

## Conclusions

- Motivation: understand the LS 55 liquid water O–H Raman band through
  simulation, with honest error accounting — not a fitted spectrum alone.
- The DIY fixture recovers the band near the 397 nm guide (technical mean
  395.2 ± 1.1 nm). Wavelength is robust; intensity and SNR are seating-limited.
- **Dominant modeling error identified:** unscaled B3LYP/def2-SVP monomer
  (no H-bond network) sits at Em ≈403.6 nm — \|Δ\| **8.35 nm** vs lab.
- Liquid AIMD (CP2K + TRAVIS, stride 8) matches within **0.85 nm** (run
  `20261118T035557Z`), showing condensed-phase polarizability dynamics are what
  the lab requires. Finer attribution of that residual remains open. Clean e2e
  wall on this hardware is ≈6 days, dominated by production AIMD with Wannier
  every step.

## Future Work

- Water envelope `20261118T035557Z` is **frozen** (`docs/runs/REFERENCE.md`,
  `data/runs/20261118T035557Z/envelope_reference.json`). Verify:
  `uv run python scripts/aimd_travis_smoke.py --verify-envelope`.
- TRAVIS/Nyquist smoke path is in place (`scripts/aimd_travis_smoke.py`: answer
  files, stride ≤ 8, CSV glob). Run it before any new multi-day collect.
- Next liquid molecule **NH₃ (ammonia)** — **on hold**. When resumed: same
  envelope (≈5–7 days); N–H stretches still need ≤ 4–5 fs collect.
  Optional later: **CH₄ (methane)** gas-phase baselines first.
- AIMD cost levers for future cells: Wannier print every *N* MD steps compatible
  with ≤ 4–5 fs Raman Δt; skip redundant coarse field passes; consider shorter
  prod only with explicit noise trade-offs.
- Improve cuvette seating in spectrometer-lab (positive seat, secure block)
  before treating intensity as quantitative.
- Longer AIMD production and larger cells when tractability allows (current
  10 ps / 32 H₂O is an educational-scale choice).
- Attribute the remaining AIMD–lab **0.85 nm**: sensitivity to cell size,
  production length, functional/basis, TRAVIS ACF, and lab peak uncertainty ---
  so the error budget is explicit, not only the overlay match.

## Proposed answers for discussion

These are **our** draft answers to the questions we would put to advisors.
Please disagree where your expertise points elsewhere.

1. **Which environment / molecule next after water?**
   **Proposal:** With liquid H₂O AIMD complete, prioritize a second **liquid**
   envelope for **NH₃ (ammonia)** (Jupiter / ice-giant relevant; same Nyquist
   lesson). In parallel, deepen **gas-phase DFT** for **CH₄ (methane)** (cool
   giant-planet / brown-dwarf opacity) before committing another multi-day AIMD.
   Keep Earth CO₂ / N₂ as later lab analogs. Cool-star TiO / VO remain
   longer-term.

2. **Gas-phase harmonics, condensed AIMD, or opacity lists first?**
   **Proposal:** For a *new* molecule without a lab Raman target yet: **gas-phase
   DFT harmonic / Raman baselines** vs NIST or literature first. For NH₃ as
   the next *liquid Raman* target: reuse the water smoke path, then AIMD.
   Defer full opacity / band-list ingestion until those baselines and advisor
   feedback justify the cost.

3. **Which observable language?**
   **Proposal:** Stay **bilingual**. Use Stokes Em (nm) for the LS 55 water
   Raman comparison; use **cm⁻¹** for astronomy opacity conversation; always
   show the Stokes map when bridging lab Em to wavenumber.

4. **Which standard lists / papers to tie to?**
   **Proposal:** Anchor expansions to **Sharp & Burrows (2007)**, **Freedman et
   al. (2014)**, and current high-P opacity discussions (AESOPUS / giant-planet
   mean opacities) already in References. Advisors: tell us what *additional*
   lists or grids you require before we expand beyond H₂O.

## References

1. spectrometer-lab — water-Raman experiment and baseline (series `20261103-1629`):
   <https://github.com/fractalclockwork/spectrometer-lab>
2. `docs/THEORY.md` — Stokes map and justification rules (this repository).
3. `docs/AIMD_LIQUID_RAMAN.md` — liquid AIMD parameter lock and references.
4. `docs/runs/20261118T035557Z_water32_aimd.md` — AIMD run report (completed).
5. `data/theory/comparison_liquid.json` — three-way metrics for run `20261118T035557Z`.
6. Separate repo `cndo-vibrational-analysis` (not yet published) — pedagogical CNDO/2 IR Hessian codebase (not part of this Raman match).
7. Brehm & Thomas — *Computing Bulk Phase Vibrational Spectra with CP2K and TRAVIS* (tutorial).
8. TRAVIS analyzer — Raman via Wannier centers + finite field.
9. Weigend & Ahlrichs, *Phys. Chem. Chem. Phys.* **7**, 3297 (2005) — def2 basis sets.
10. Scott & Radom, *J. Phys. Chem.* **100**, 16502 (1996) — DFT vibrational scale factors (cited as **not** applied here for def2-SVP / liquid H-bonding).
11. Sharp & Burrows, *ApJS* **168**, 140 (2007) — atomic and molecular opacities for brown-dwarf and giant-planet atmospheres (H₂O, CH₄, NH₃, CO roles by temperature).
12. Freedman et al., *ApJS* **214**, 25 (2014) — gaseous mean opacities for giant-planet and ultracool-dwarf atmospheres.
13. Recent high-pressure opacity work (e.g. AESOPUS 2.1; giant-planet mean-opacity tables) — underscores that high-P / non-ideal regimes remain an active limitation and motivate careful research before claiming models there.
