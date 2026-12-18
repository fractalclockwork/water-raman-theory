# TRAVIS Raman from CP2K AIMD

Open-source bulk Raman via polarizability autocorrelation
([TRAVIS IR/Raman notes](https://www.travis-analyzer.de/files/travis_ir_raman.pdf);
[CP2K+TRAVIS tutorial](https://brehm-research.de/files/spec_tutorial_2018.pdf)).

## Prerequisites

- `travis` binary in `PATH` ([travis-analyzer.de](https://www.travis-analyzer.de/))
- CP2K production trajectory + Wannier centers from `../cp2k/` (`prod.inp`)

## Two-pass Raman (summary)

1. **Pass A — generate field jobs**  
   Run TRAVIS on the Wannier trajectory; choose function `raman`; answer yes to
   create CP2K inputs that recompute Wannier centers under an external field
   (`travis_field_au: 5.0e-4` in `configs/water_raman.yaml`).

2. **Run CP2K** on each generated field input (MPI/CUDA as available).

3. **Pass B — build spectrum**  
   Re-run TRAVIS to read field results and write `spectrum_raman*.csv`
   (wavenumber cm⁻¹, intensity).

Interactive prompts vary by TRAVIS version; follow the official Raman section
of the TRAVIS documentation. Record the exact command log under
`aimd/travis/run_log.txt` when you produce production spectra.

## Bridge to this repo

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv aimd/travis/spectrum_raman.csv
```

For CI / dry-run without AIMD:

```bash
uv run python scripts/travis_raman_to_stokes.py \
  --travis-csv tests/fixtures/travis_raman_oh_stretch.csv
```
