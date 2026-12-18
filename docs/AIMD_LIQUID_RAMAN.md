# Liquid water Raman via CP2K AIMD + TRAVIS

## Purpose

The lab measures **liquid** distilled-water Raman (series `20261103-1629`, Ex 350 nm,
guide ≈397 nm ≈ 3400 cm⁻¹). A gas-phase harmonic monomer cannot model the H-bond
network that shapes that band. This document defines the **open-source AIMD**
path used as the liquid model, and how it is compared to the educational PySCF
monomer baseline and to the lab.

**Integrity:** no empirical frequency scale or liquid shift is applied to
computed spectra. Parameters below are justified by experiment, literature, or
the established CP2K+TRAVIS tutorial workflow.

## Method (established practice)

1. **Classical pre-equilibration** (GROMACS) — AIMD on the picosecond scale cannot
   equilibrate liquid structure; force-field MD is required first
   ([Brehm et al., CP2K+TRAVIS bulk spectra tutorial](https://brehm-research.de/files/spec_tutorial_2018.pdf)).
2. **AIMD production** (CP2K Quickstep) — periodic liquid water at DFT level.
3. **Raman spectrum** (TRAVIS) — Wannier centers + finite-field polarizabilities;
   Fourier transform of the polarizability autocorrelation
   ([TRAVIS IR/Raman notes](https://www.travis-analyzer.de/files/travis_ir_raman.pdf)).
4. **Stokes map** — same optical conversion as the monomer path
   (`docs/THEORY.md`) at Ex 350 nm; overlay on spectrometer-lab data.

Stack is fully open source: GROMACS, CP2K (GPL), TRAVIS (GPL), this Python package.

## Locked educational/research parameters

| Parameter | Value | Justification |
|-----------|-------|----------------|
| N(H₂O) | 32 | Standard TRAVIS/CP2K teaching box size |
| T | 300 K | Ambient liquid water |
| Density | ≈1.0 g cm⁻³ | Liquid water |
| FF model | SPC/E | Open, common rigid water for pre-eq |
| FF length | ≥1 ns NVT after EM (fixed L at ≈1 g cm⁻³) | Structure equilibration; NPT skipped for N=32 (L≈0.99 nm vs cutoff) |
| AIMD functional | BLYP-D3 | Common CP2K water / TRAVIS practice |
| Basis / cutoff | DZVP-MOLOPT-SR-GTH, 400 Ry | CP2K MOLOPT short-range; tutorial-scale |
| Timestep | 0.5 fs | Typical AIMD water |
| Production | 10 ps after short AIMD equilibration | **Tractability choice**; published spectra often use longer runs — report this limit |
| TRAVIS field | 5.0×10⁻⁴ a.u. | TRAVIS default / tutorial recommendation |
| Raman window | focus O–H stretch ≈2800–3800 cm⁻¹ for lab compare | Matches liquid band vs LS 55 guide |

## Parallelism / GPU

- Run CP2K with MPI (`cp2k.psmp`) and OpenMP threads as available.
- Use a CUDA-enabled CP2K build when present (`cp2k.psmp` linked to CUDA libs);
  the workflow does not require a custom DFT engine.
- Post-process (Stokes / compare) stays in Python unless/until profiling demands C++.

## How to run

### Docker (recommended)

No host AIMD tools required. See [`DOCKER_AIMD.md`](DOCKER_AIMD.md).

```bash
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml run --rm aimd ./scripts/docker_e2e.sh smoke
docker compose -f docker/docker-compose.yml run --rm aimd ./scripts/docker_e2e.sh full
```

### Host install

```bash
# Prerequisites: gmx, cp2k.psmp (or cp2k.popt), travis in PATH
./scripts/run_aimd_pipeline.sh gromacs
./scripts/run_aimd_pipeline.sh cp2k_eq
./scripts/run_aimd_pipeline.sh cp2k_prod
# Then TRAVIS two-pass Raman (aimd/travis/README.md, aimd/travis/raman_batch.md)
uv run python scripts/travis_raman_to_stokes.py --travis-csv path/to/spectrum_raman.csv
uv run python scripts/compare_monomer_aimd_lab.py
```

Without CP2K/TRAVIS installed, use the fixture CSV under `tests/fixtures/` to
exercise Stokes + three-way compare smoke tests.

## Frozen water envelope

Run **`20261118T035557Z`** (stride **8**) is the frozen liquid H₂O reference
([`docs/runs/REFERENCE.md`](runs/REFERENCE.md)). Do not cite archived stride-20.

## TRAVIS / Nyquist smoke (before any new multi-day collect)

Host path — no overnight AIMD:

```bash
uv run python scripts/aimd_travis_smoke.py
uv run python scripts/aimd_travis_smoke.py --verify-envelope
uv run python scripts/aimd_travis_smoke.py --with-fixture-compare
```

Checks: `pol_answers.txt` / `raman_answers.txt` present and long enough; planned
stride ≤ **8** (Nyquist covers O–H); spectrum CSV glob; optional frozen-envelope
verify. Docker `./scripts/docker_e2e.sh smoke` runs the same preflight first.

## References

1. Brehm, Thomas — *Computing Bulk Phase Vibrational Spectra with CP2k and TRAVIS* (tutorial PDF).
2. TRAVIS analyzer — Raman via Wannier + finite field (travis-analyzer.de).
3. spectrometer-lab — water-Raman experiment and series `20261103-1629`.
4. Weigend & Ahlrichs; Grimme D3 — basis / dispersion as cited in CP2K docs for BLYP-D3.
