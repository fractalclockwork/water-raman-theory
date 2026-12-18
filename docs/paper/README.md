# Paper

LaTeX write-up of the water Raman results, in the house style of
the `how-to-write` style guide (not yet public).

```bash
uv run python scripts/make_paper_figures.py --usetex   # figures/ + data/theory/paper_metrics.json
cd docs/paper && latexmk -pdf main.tex
```

The figure script reads only frozen artifacts (lab series `20261103-1629`,
`data/theory/water_dft_result.json`, `aimd/travis/spectrum_raman.csv` from run
`20261118T035557Z`); it does not rerun DFT or AIMD.

Figure text is typeset by LaTeX (`--usetex`) so it matches the paper's Latin
Modern fonts exactly. This needs a TeX install with `cm-super`
(Debian/Ubuntu: `sudo apt install cm-super-minimal`). Without it, drop
`--usetex`: matplotlib's built-in mathtext renders nearly identical figures in
LM Roman 10 with Computer Modern math.
