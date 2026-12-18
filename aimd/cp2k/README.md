# CP2K AIMD inputs (32 H₂O)

## Prerequisites

- `cp2k.psmp` (MPI) or `cp2k.popt` in `PATH`
- GTH potentials + MOLOPT basis in `CP2K_DATA_DIR` (or absolute `BASIS_SET_FILE_NAME` / `POTENTIAL_FILE_NAME`)
- Initial structure from GROMACS: `../gromacs/water32_eq.gro` converted to XYZ, or `../gromacs/water32_init.xyz` for dry runs

## Stages

```bash
./scripts/run_aimd_pipeline.sh cp2k_eq    # short AIMD equilibration
./scripts/run_aimd_pipeline.sh cp2k_prod   # 10 ps production + Wannier
```

## Files

| File | Role |
|------|------|
| `eq.inp` | 1 ps AIMD equilibration |
| `prod.inp` | 10 ps production; prints coordinates + Wannier centers for TRAVIS |
| `convert_gro_to_xyz.py` | GRO → XYZ + cell for CP2K `&COORD` / `&CELL` |
