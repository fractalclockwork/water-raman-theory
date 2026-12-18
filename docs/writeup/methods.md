# Methods

## Laboratory measurement

Distilled-water Raman was acquired on a PerkinElmer LS 55 (DIY square-bore
cuvette fixture) as documented in spectrometer-lab series `20261103-1629`
([experiment](https://github.com/fractalclockwork/spectrometer-lab/blob/main/docs/experiments/water-raman.md),
[baseline](https://github.com/fractalclockwork/spectrometer-lab/blob/main/docs/assessment/water-raman-baseline.md)).

| Parameter | Value |
|-----------|------:|
| Excitation | 350.0 nm |
| Emission window | 380–420 nm |
| Slits | 10 nm |
| Step / speed | 2.0 nm / 120 nm/min |
| Guide peak | 397 nm (~3400 cm⁻¹ guide; Stokes map of Em 397 nm = 3382.5 cm⁻¹) |
| Sample | Distilled water, UV quartz cuvette |

Blank-corrected technical replicates (n = 5) are averaged for comparison. Peak
positions are taken from published run sidecars; continuum residuals use a linear
wing baseline on 380–386 and 410–420 nm (same practice as the lab assessment).

## Electronic structure

Gas-phase H₂O was treated with Kohn–Sham DFT in [PySCF](https://pyscf.org):

| Setting | Value |
|---------|-------|
| Functional | B3LYP |
| Basis | def2-SVP |
| Charge / multiplicity | 0 / singlet |
| Geometry | geomeTRIC optimization from a standard starting structure |
| Hessian | Analytic second derivatives at the optimized geometry |
| Frequencies | Mass-weighted harmonic analysis (`pyscf.hessian.thermo`) |

No empirical frequency scaling is applied in the primary comparison so that the
raw harmonic gas-phase result is transparent against the liquid lab band.

## Raman activities

Static dipole polarizabilities are evaluated by finite-field differentiation of
the dipole moment. Cartesian normal modes from the harmonic analysis are used to
displace the nuclei (±0.01 a₀); polarizability derivatives \(\mathrm{d}\boldsymbol\alpha/\mathrm{d}Q\)
yield Placzek Raman activities \(45\bar\alpha'^2 + 7\gamma'^2\). Relative
activities weight the stick / broadened Stokes spectrum; absolute lab counts are
not modeled.

## Stokes map to emission wavelength

With excitation wavelength \(\lambda_\mathrm{ex}\) in nm and Stokes shift
\(\Delta\tilde\nu\) in cm⁻¹,

\[
\frac{1}{\lambda_\mathrm{em}}
  = \frac{1}{\lambda_\mathrm{ex}}
  - \frac{\Delta\tilde\nu}{10^{7}}.
\]

At Ex 350 nm, a 3400 cm⁻¹ shift maps to Em ≈ 397.3 nm. Theory sticks are
Gaussian-broadened (FWHM 10 nm, matching the lab Em slit) on a 380–420 nm grid
for overlay visualization only — not a fitted liquid lineshape.

## Liquid AIMD (CP2K + TRAVIS)

Liquid water Raman uses the open-source CP2K AIMD + TRAVIS polarizability
autocorrelation workflow (32 H₂O educational box; BLYP-D3; 10 ps production).
Classical SPC/E pre-equilibration (GROMACS) precedes AIMD. Full parameter
justification: [`docs/AIMD_LIQUID_RAMAN.md`](../AIMD_LIQUID_RAMAN.md). Spectra are
Stokes-mapped with the same Ex 350 nm conversion; no empirical frequency scale.
Three-way comparison: monomer vs AIMD vs lab (`scripts/compare_monomer_aimd_lab.py`).

**Nyquist / sampling.** Polarizability frames must resolve the O–H stretch window
(~2800–3800 cm⁻¹). Science collect for run `20261118T035557Z` uses **stride 8**
(4 fs → Nyquist ≈ 4169 cm⁻¹; `oh_window_hit: true`). An earlier stride-20
(10 fs) collect undersampled that window and is archived — do not cite. Run note:
[`docs/runs/20261118T035557Z_water32_aimd.md`](../runs/20261118T035557Z_water32_aimd.md).
