# Discussion

## Gas-phase monomer vs liquid water

The laboratory feature is the **liquid** O–H stretch Raman band: broad, red-shifted
by hydrogen bonding, and centered near ~3400 cm⁻¹ (Em ~397 nm at Ex 350 nm). The
DFT calculation is a **gas-phase harmonic monomer**. Unscaled B3LYP/def2-SVP
stretches near 3790–3890 cm⁻¹ therefore map to Em ~403–405 nm and disagree with
the liquid peak by several nm / hundreds of cm⁻¹.

That offset is a physical statement, not a failed fit. The **liquid** model is
CP2K AIMD + TRAVIS (polarizability autocorrelation), compared side-by-side with
the monomer and the lab (`docs/AIMD_LIQUID_RAMAN.md`). Run `20261118T035557Z`
(stride-8 collect) places the AIMD O–H band max at **396.05 nm** versus lab
**395.20 nm** (\|Δ\| **0.85 nm**), while the monomer remains at **403.55 nm**
(\|Δ\| **8.35 nm**) — the measured gas–liquid gap is ~7.5 nm / ~469 cm⁻¹.
Closing the monomer–lab gap uses that AIMD path—not an ad hoc scale factor on
gas-phase frequencies.

## No unjustified corrections

Empirical B3LYP scale factors such as 0.9614 (Scott & Radom, for B3LYP/6-31G(d)
harmonics → fundamentals) are **not** applied here: (i) this calculation uses
def2-SVP, (ii) scaling does not model liquid H-bonding, and (iii) project policy
requires every factor to be justified by this experiment or applicable literature
before it enters the pipeline (`docs/THEORY.md`).

## Instrument and fixture limits

Spectrometer-lab’s DIY holder (Gate D still open) yields technical peaks at
**395.2 ± 1.1 nm** (n = 5) with absolute-peak SNR ~117 ± 29 — about 4× below the
factory water-Raman `500:1` claim. Reseat intensity is unstable; calibration
set SNR averages ~123. Peak **wavelength** is the robust comparison quantity;
intensity and SNR are not used as theory targets.

## Related work

Pedagogical CNDO/2 IR harmonics live in sibling
[`../../../cndo-vibrational-analysis`](../../../cndo-vibrational-analysis)
(separate repo; not part of this Raman match).

## Conclusions

1. The DIY LS 55 fixture recovers the liquid water O–H Raman band (technical mean
   **395.2 nm** near the **397 nm** guide).
2. The gas-phase B3LYP/def2-SVP monomer sits longward of the lab band
   (\|Δ\| **8.35 nm**) as expected for an unscaled harmonic stretch without
   hydrogen bonding — that offset is reported, not fitted away.
3. CP2K AIMD + TRAVIS (stride-8 collect, run `20261118T035557Z`) places the
   liquid O–H max at **396.05 nm** (\|Δ\| vs lab **0.85 nm**; vs guide **0.95 nm**)
   with no empirical frequency scale; clean e2e wall ~6 days on this GPU host.
4. Closing the monomer–lab gap uses the liquid AIMD path, not an ad hoc scale
   factor on gas-phase frequencies (`docs/THEORY.md`).

## Future work

- Water envelope **`20261118T035557Z` is frozen**
  ([`docs/runs/REFERENCE.md`](../runs/REFERENCE.md)); verify with
  `uv run python scripts/aimd_travis_smoke.py --verify-envelope`.
- TRAVIS/Nyquist smoke path is in place (`scripts/aimd_travis_smoke.py`); run it
  before any new multi-day collect.
- **NH₃** liquid (and parallel **CH₄** gas baselines) — **on hold**.
- Fixture seating improvements before treating intensity as quantitative.

## Reproducibility

All lab inputs are fetched from the published spectrometer-lab tree. Monomer
overlay:

```bash
uv run python scripts/fetch_lab_data.py
uv run python scripts/run_water_dft.py
uv run python scripts/compare_to_lab.py
```

Liquid Stokes map and three-way overlay (after TRAVIS Raman CSV exists):

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv aimd/travis/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

Configuration is locked in `configs/water_raman.yaml` with inline justifications.
Fuller advisor narrative: [`docs/advisor-report.md`](../advisor-report.md).

## References

1. spectrometer-lab — water-Raman experiment and baseline (series `20261103-1629`):
   <https://github.com/fractalclockwork/spectrometer-lab>
2. [`docs/THEORY.md`](../THEORY.md) — Stokes map and justification rules.
3. [`docs/AIMD_LIQUID_RAMAN.md`](../AIMD_LIQUID_RAMAN.md) — liquid AIMD parameter lock.
4. [`docs/runs/20261118T035557Z_water32_aimd.md`](../runs/20261118T035557Z_water32_aimd.md) — AIMD run report.
5. `data/theory/comparison_liquid.json` — three-way metrics for run `20261118T035557Z`.
6. Sibling `../cndo-vibrational-analysis` — pedagogical CNDO/2 IR (not this Raman match).
7. Brehm & Thomas — *Computing Bulk Phase Vibrational Spectra with CP2K and TRAVIS*.
8. Weigend & Ahlrichs, *Phys. Chem. Chem. Phys.* **7**, 3297 (2005) — def2 basis sets.
9. Scott & Radom, *J. Phys. Chem.* **100**, 16502 (1996) — DFT scale factors (**not** applied here).
