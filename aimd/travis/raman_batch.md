# TRAVIS Raman — batch notes (calibrated May 2021 Ubuntu package)

TRAVIS spectroscopy is interactive. Prefer answer files (`-i`) over expect.

## Prerequisites (after AIMD prod)

- Per-step Wannier dumps: `aimd/cp2k/water32_prod-HOMO_centers_s1-1_*.xyz`
- Concatenate. Prefer **stride 8** (4 fs → Nyquist ≈4169 cm⁻¹, covers O–H).
  Stride 20 (10 fs) is archived educational-only (Nyquist ≈1668 cm⁻¹).

```bash
python3 scripts/concat_cp2k_wannier_xyz.py --stride 8 \
  --out aimd/travis/water32_prod-wannier_s8.xyz
ln -sfn water32_prod-wannier_s8.xyz aimd/travis/water32_prod-wannier_current.xyz
```

## Phase A — `pol` (generate CP2K field inputs)

```bash
cd aimd/travis
travis -nocolor -p water32_prod-wannier_s8.xyz -i pol_answers.txt
```

Creates `polarizability/polarizability_{xp,xn,yp,...}.inp` + `polarizability_reftraj.xyz`.

Patch potentials for official CP2K image data:

```bash
sed -i 's/POTENTIAL_FILE_NAME POTENTIAL/POTENTIAL_FILE_NAME GTH_POTENTIALS/' \
  polarizability/polarizability_*.inp
```

For isotropic liquid, **forward-difference X only** (`xp`) is the educational minimum.

## Phase A2 — CP2K field REFTRAJ

```bash
cd polarizability
cp2k.psmp -i polarizability_xp.inp -o polarizability_xp.out
# → polarizability_xp-*-wannier*.xyz  (rename to polarizability_xp-wannier.xyz if needed)
```

## Phase B — `raman` → spectrum CSV

`raman_answers.txt` must cover every prompt through **start frame** and
**write session input** (`no`). A short file aborts before any CSV is written.

```bash
cd aimd/travis
travis -nocolor -p water32_prod-wannier_s8.xyz -i raman_answers.txt
# May 2021 package writes raman_spectrum_unpol_H2O.csv
```

Or: `./scripts/run_travis_raman_finish.sh` after `xp` completes (chained from
`scripts/run_field_xp_phase.sh`). Docker if host has no `travis`.

**Nyquist:** stride **8** / 4 fs → ~**4169 cm⁻¹** (O–H window covered). Stride 20 /
10 fs → ≈1668 cm⁻¹ only (archived).

**ACF depth:** must be **≤ evaluated timesteps**. Stride-8 (≈2499 usable) →
**2048**; stride-20 (≈999) → **512**.

## Stokes / compare

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv aimd/travis/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

## Locked parameters

| Item | Value |
|------|--------|
| Field | 5.0×10⁻⁴ a.u. |
| Cell | 985.55 pm (9.8555 Å) |
| Frame Δt (stride 8) | 4 fs |
| ACF depth | 2048 (≤ evaluated frames) |
| Output CSV | `raman_spectrum_unpol_H2O.csv` → `spectrum_raman.csv` |
| Wannier type | element `X` (hide; do not assign) |

Record interactive logs under `aimd/travis/*_run.log`.
