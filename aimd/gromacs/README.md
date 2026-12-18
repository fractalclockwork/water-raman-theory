# GROMACS pre-equilibration (32 H₂O, SPC/E)

Classical pre-equilibration is required before AIMD
(`docs/AIMD_LIQUID_RAMAN.md`).

## Prerequisites

- GROMACS (`gmx`) in `PATH`
- SPC/E topology (shipped `spce.itp` + `topol.top`)

## Stages

```bash
# From repo root
./scripts/run_aimd_pipeline.sh gromacs
```

This will:

1. Build a ~9.86 Å cubic box with 32 waters (`build_box.py`; `.gro` in **nm**)
2. Energy minimize
3. NVT equilibrate (1 ns at 300 K, fixed density ~1 g cm⁻³)
4. Write `water32_eq.gro` and convert to CP2K XYZ/cell (**Å**) via
   `aimd/cp2k/convert_gro_to_xyz.py`

NPT is not used for N=32: L≈0.99 nm forces cutoffs ≤0.45 nm, and barostats
are unreliable at that size. Density comes from the cubic pack.

Docker smoke uses `AIMD_GMX_NVT_MDP=nvt.smoke.mdp` (~20 ps).

## Files

| File | Role |
|------|------|
| `build_box.py` | Generate initial packed coordinates |
| `spce.itp` / `topol.top` | SPC/E topology (`[ atomtypes ]` in `topol.top`) |
| `minim.mdp` / `nvt.mdp` / `nvt.smoke.mdp` | MD parameters |
| `npt.mdp` | Optional / unused for N=32 educational box |
| `water32_eq.gro` | Output after successful run |
