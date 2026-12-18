# Theory notes: Stokes Raman map and justification rules

## Scientific integrity

Every numeric choice in the workflow must be justified by **this experiment**
(spectrometer-lab) or **cited literature**. Do not introduce empirical scale
factors, liquid shifts, or fitted broadenings that change computed frequencies
unless each constant is documented with a specific reference and applicability
to the stated model chemistry.

Two theory arms are kept distinct:

| Arm | Role |
|-----|------|
| **PySCF monomer** (B3LYP/def2-SVP, raw harmonic) | Educational **gas-phase** baseline |
| **CP2K AIMD + TRAVIS** | **Liquid** water Raman (polarizability autocorrelation) |

See [`docs/AIMD_LIQUID_RAMAN.md`](AIMD_LIQUID_RAMAN.md) for the liquid method.
Disagreement between arms and vs lab is reported, not absorbed into hidden
corrections.

## Stokes wavelength conversion

For Raman scattering with excitation wavelength $\lambda_\mathrm{ex}$ (nm) and
vibrational shift $\Delta\tilde\nu$ (cm⁻¹), the Stokes emission wavelength is

```math
\frac{1}{\lambda_\mathrm{em}} = \frac{1}{\lambda_\mathrm{ex}} - \frac{\Delta\tilde\nu}{10^{7}}
```

with $\lambda$ in nm. Example: Ex `350 nm` + `3400 cm⁻¹` → Em ≈ `397.3 nm`.

Inverse (observed Em → Stokes shift):

```math
\Delta\tilde\nu = 10^{7}\left(\frac{1}{\lambda_\mathrm{ex}} - \frac{1}{\lambda_\mathrm{em}}\right)
```

**Justification:** optical definition of the Stokes shift; Ex `350 nm` and guide
Em `397 nm` (~`3400 cm⁻¹` O–H) match the PerkinElmer LS 55 water-Raman check and
spectrometer-lab procedure.

## Gas-phase monomer (PySCF)

| Choice | Value | Justification |
|--------|-------|-----------------|
| Functional | B3LYP | Hybrid DFT for vibrational spectra (e.g. Scott & Radom, *J. Phys. Chem.* **100**, 16502 (1996)) |
| Basis | def2-SVP | Weigend & Ahlrichs, *Phys. Chem. Chem. Phys.* **7**, 3297 (2005) |
| Molecule | gas-phase H₂O | **Not** a liquid model |
| Frequencies | raw harmonic | No empirical scale (e.g. 0.9614 is for B3LYP/6-31G(d) fundamentals, wrong basis here, and does not model liquid H-bonding) |

## Liquid model (CP2K + TRAVIS)

Liquid O–H Raman requires a fluctuating H-bond network: AIMD trajectory +
Fourier transform of the polarizability autocorrelation (CP2K + TRAVIS open-source
workflow). Parameters (32 waters, BLYP-D3, 10 ps production, etc.) are locked and
justified in [`AIMD_LIQUID_RAMAN.md`](AIMD_LIQUID_RAMAN.md).

## Display broadening (monomer overlay)

`broadening_fwhm_nm: 10` matches the lab Em slit (10 nm) for monomer stick
visualization only — not a fitted liquid lineshape. AIMD/TRAVIS spectra already
carry dynamical broadening from the trajectory.

## Monomer Raman activities

Polarizability derivatives along mass-weighted normal modes (finite differences).
Relative activities weight sticks; absolute lab counts are not modeled.
