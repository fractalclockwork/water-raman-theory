#!/usr/bin/env python3
"""Figures and robustness metrics for the LaTeX paper (docs/paper/).

Reads frozen artifacts only (no recompute of DFT or AIMD):
  - lab series 20261103-1629 (technical replicates)
  - data/theory/water_dft_result.json (PySCF monomer)
  - aimd/travis/spectrum_raman.csv (TRAVIS, run 20261118T035557Z, stride 8)

Writes docs/paper/figures/*.pdf and data/theory/paper_metrics.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from water_raman_theory.aimd.travis_stokes import load_travis_raman_csv
from water_raman_theory.config import load_config, resolve_path
from water_raman_theory.convert.stokes import (
    em_nm_to_stokes_cm1,
    modes_to_em_spectrum,
    stokes_cm1_to_em_nm,
)
from water_raman_theory.io.lab import lab_series_dir, load_technical_mean_spectrum

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "docs" / "paper" / "figures"
METRICS = ROOT / "data" / "theory" / "paper_metrics.json"

# Validated categorical slots 1-3 (dataviz reference palette, light surface).
C_LAB = "#257de0"
C_MONO = "#f47230"
C_AIMD = "#00b894"
INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"

# Gas-phase H2O experimental fundamentals (Shimanouchi, NSRDS-NBS 39, 1972).
GAS_NU1_CM1 = 3657.0

# Last bins below Nyquist carry a truncation artifact (Fig. S1); not used.
NU_DISPLAY_MAX = 4100.0

TRAVIS_LASER_CM1 = 20000.0  # TRAVIS default used in raman_answers.txt


# usetex: figure text is typeset by LaTeX with the paper's fonts (needs cm-super).
USETEX_PREAMBLE = r"\usepackage[T1]{fontenc}\usepackage{lmodern}\usepackage{amsmath}"


def style(usetex: bool = False) -> None:
    if usetex:
        plt.rcParams.update({"text.usetex": True, "text.latex.preamble": USETEX_PREAMBLE})
    plt.rcParams.update(
        {
            "font.family": "serif",
            # Exact face: "Latin Modern Roman" can resolve to the 6 pt design.
            "font.serif": ["LM Roman 10", "DejaVu Serif"],
            "mathtext.fontset": "cm",
            "font.size": 9,
            "axes.edgecolor": INK2,
            "axes.labelcolor": INK,
            "axes.linewidth": 0.6,
            "xtick.color": INK2,
            "ytick.color": INK2,
            "xtick.labelcolor": INK,
            "ytick.labelcolor": INK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.5,
            "legend.frameon": False,
        }
    )


def fwhm(x: np.ndarray, y: np.ndarray) -> float:
    """Full width at half max of the main peak, linear interpolation."""
    i = int(np.argmax(y))
    half = y[i] / 2.0
    lo = i
    while lo > 0 and y[lo] > half:
        lo -= 1
    hi = i
    while hi < len(y) - 1 and y[hi] > half:
        hi += 1
    xl = np.interp(half, [y[lo], y[lo + 1]], [x[lo], x[lo + 1]])
    xr = np.interp(half, [y[hi], y[hi - 1]], [x[hi], x[hi - 1]])
    return float(xr - xl)


def triangle_convolve(grid: np.ndarray, y: np.ndarray, fwhm_nm: float) -> np.ndarray:
    """Convolve with a triangular slit function (monochromator bandpass)."""
    step = float(grid[1] - grid[0])
    half = int(round(fwhm_nm / step))
    k = 1.0 - np.abs(np.arange(-half, half + 1)) / (half + 1)
    k /= k.sum()
    return np.convolve(y, k, mode="same")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--usetex", action="store_true", help="typeset figure text with LaTeX (needs cm-super)")
    ap.add_argument("--out-dir", type=Path, default=FIG_DIR, help="where to write the figure PDFs")
    args = ap.parse_args(argv)
    style(usetex=args.usetex)
    fig_dir = args.out_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    cfg = load_config(None)
    ex = float(cfg["excitation_nm"])
    slit = float(cfg["broadening_fwhm_nm"])
    oh_lo = float(cfg["aimd"]["oh_stretch_lo_cm1"])
    oh_hi = float(cfg["aimd"]["oh_stretch_hi_cm1"])

    # --- Lab -------------------------------------------------------------
    series = lab_series_dir(resolve_path(cfg, "lab_dir"), cfg["lab_series"])
    lab = load_technical_mean_spectrum(series, replicate_kinds=("technical",))
    wl = np.asarray(lab["wavelength_nm"], float)
    resid = np.asarray(lab["residual"], float)
    resid_n = resid / resid.max()
    peaks = np.asarray(lab["peak_nm_list"], float)
    lab_peak = float(peaks.mean())
    lab_sd = float(peaks.std(ddof=1))
    lab_fwhm_nm = fwhm(wl, resid_n)
    lab_cm1 = float(em_nm_to_stokes_cm1(lab_peak, ex))
    lab_sd_cm1 = float(
        (em_nm_to_stokes_cm1(lab_peak + lab_sd, ex) - em_nm_to_stokes_cm1(lab_peak - lab_sd, ex)) / 2
    )

    # --- Monomer ---------------------------------------------------------
    mono = json.loads((ROOT / "data/theory/water_dft_result.json").read_text())
    mspec = modes_to_em_spectrum(
        mono["frequencies_cm1"],
        mono["raman_activities"],
        excitation_nm=ex,
        grid_lo_nm=360.0,
        grid_hi_nm=420.0,
        grid_step_nm=0.1,
        fwhm_nm=slit,
    )

    # --- AIMD ------------------------------------------------------------
    tr = load_travis_raman_csv(ROOT / "aimd/travis/spectrum_raman.csv")
    nu = tr["wavenumber_cm1"]
    inten = tr["intensity"]
    nyq = float(nu.max())
    win = (nu >= oh_lo) & (nu <= oh_hi)

    def band_max(weights: np.ndarray) -> float:
        y = inten * weights
        return float(nu[win][np.argmax(y[win])])

    ones = np.ones_like(nu)
    nu0_350 = 1e7 / ex
    reweight = ((nu0_350 - nu) / (TRAVIS_LASER_CM1 - nu)) ** 4
    raw_max = band_max(ones)
    rew_max = band_max(reweight)
    centroid = float(np.sum(nu[win] * inten[win]) / np.sum(inten[win]))

    # Em-space spectrum on a fine grid; intensity per unit wavelength
    # (Jacobian d(nu)/d(lambda) = 1e7 / lambda^2).
    g = np.arange(370.0, 430.0 + 1e-9, 0.05)
    g_cm1 = em_nm_to_stokes_cm1(g, ex)
    keep = nu <= NU_DISPLAY_MAX
    y_em = np.interp(g_cm1, nu[keep], (inten * reweight)[keep], left=0, right=0) * 1e7 / g**2
    y_conv = triangle_convolve(g, y_em, slit)
    sel = (g >= 380) & (g <= 420)
    conv_peak_nm = float(g[sel][np.argmax(y_conv[sel])])
    conv_fwhm_nm = fwhm(g[sel], y_conv[sel] / y_conv[sel].max())

    aimd = {
        "raw_band_max_cm1": raw_max,
        "raw_band_max_em_nm": float(stokes_cm1_to_em_nm(raw_max, ex)),
        "laser350_band_max_cm1": rew_max,
        "laser350_band_max_em_nm": float(stokes_cm1_to_em_nm(rew_max, ex)),
        "centroid_cm1": centroid,
        "centroid_em_nm": float(stokes_cm1_to_em_nm(centroid, ex)),
        "slit_convolved_peak_em_nm": conv_peak_nm,
        "slit_convolved_peak_cm1": float(em_nm_to_stokes_cm1(conv_peak_nm, ex)),
        "slit_convolved_fwhm_nm": conv_fwhm_nm,
        "nyquist_cm1": nyq,
    }
    for k in ("raw_band_max_em_nm", "laser350_band_max_em_nm", "centroid_em_nm", "slit_convolved_peak_em_nm"):
        aimd["delta_lab_" + k] = aimd[k] - lab_peak

    stretch_cm1 = max(
        (f for f, a in zip(mono["frequencies_cm1"], mono["raman_activities"]) if f > 2000),
        key=lambda f: dict(zip(mono["frequencies_cm1"], mono["raman_activities"]))[f],
    )
    metrics = {
        "excitation_nm": ex,
        "slit_nm": slit,
        "lab": {
            "n_technical": int(peaks.size),
            "peak_nm_mean": lab_peak,
            "peak_nm_sd": lab_sd,
            "peak_nm_list": peaks.tolist(),
            "peak_cm1": lab_cm1,
            "peak_sd_cm1": lab_sd_cm1,
            "fwhm_nm": lab_fwhm_nm,
            "sampling_step_nm": float(wl[1] - wl[0]),
        },
        "monomer": {
            "stretch_cm1": float(stretch_cm1),
            "stretch_em_nm": float(stokes_cm1_to_em_nm(stretch_cm1, ex)),
            "frequencies_cm1": mono["frequencies_cm1"],
            "gas_exp_nu1_cm1": GAS_NU1_CM1,
            "harmonic_minus_gas_exp_cm1": float(stretch_cm1 - GAS_NU1_CM1),
            "gas_exp_minus_lab_cm1": float(GAS_NU1_CM1 - lab_cm1),
        },
        "aimd": aimd,
        "note": "Robustness of AIMD O-H peak to peak definition; no frequency scaling.",
    }
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n")

    # --- Figure 1: three panels, shared Em axis ---------------------------
    fig, axs = plt.subplots(3, 1, figsize=(5.2, 6.0), sharex=True)
    xlo, xhi = 380.0, 420.0

    ax = axs[0]
    ax.plot(wl, resid_n, color=C_LAB, lw=1.6, marker="o", ms=3.2, zorder=3)
    ax.axvspan(lab_peak - lab_sd, lab_peak + lab_sd, color=C_LAB, alpha=0.12, lw=0)
    ax.set_title(r"(a) Lab, technical mean ($n=5$), shaded $\pm$1 s.d. of peak", loc="left", fontsize=9, color=INK)

    ax = axs[1]
    gm = np.asarray(mspec["grid_nm"])
    sm = np.asarray(mspec["spectrum"])
    ax.plot(gm, sm / sm.max(), color=C_MONO, lw=1.6)
    for e, a in zip(mspec["em_nm"], mspec["activities_norm"]):
        if xlo <= e <= xhi:
            ax.vlines(e, 0, a, color=C_MONO, lw=1.2)
    ax.set_title("(b) Gas-phase monomer, B3LYP/def2-SVP harmonic", loc="left", fontsize=9, color=INK)

    ax = axs[2]
    ax.plot(g, y_em / y_em[sel].max(), color=C_AIMD, lw=0.7, alpha=0.75)
    ax.plot(g, y_conv / y_conv[sel].max(), color=C_AIMD, lw=1.8)
    ax.set_title("(c) Liquid AIMD, BLYP-D3, 32 H$_2$O", loc="left", fontsize=9, color=INK)
    ax.text(404.5, 0.62, "convolved with\n10 nm slit", color=INK, fontsize=8)
    ax.text(390.5, 0.62, "unconvolved", color=INK, fontsize=8, ha="right")

    for ax in axs:
        ax.axvline(lab_peak, color=INK2, ls="--", lw=0.8, zorder=1)
        ax.set_xlim(xlo, xhi)
        ax.set_ylim(-0.15, 1.12)
        ax.set_ylabel("Norm. intensity")
    axs[-1].set_xlabel("Emission wavelength (nm), excitation 350 nm")
    top = axs[0].secondary_xaxis(
        "top",
        functions=(lambda x: em_nm_to_stokes_cm1(x, ex), lambda s: stokes_cm1_to_em_nm(s, ex)),
    )
    top.set_xlabel("Raman shift (cm$^{-1}$)")
    top.set_xticks([2500, 3000, 3500, 4000])
    fig.tight_layout(h_pad=0.6)
    fig.savefig(fig_dir / "spectra-three-arms.pdf")
    plt.close(fig)

    # --- Figure 2: peak ladder in Raman shift -----------------------------
    rows = [
        ("Monomer, harmonic (B3LYP/def2-SVP)", stretch_cm1, None, C_MONO),
        (r"Gas-phase fundamental $\nu_1$ (exp.)", GAS_NU1_CM1, None, INK2),
        ("LS 55 guide (397 nm)", float(em_nm_to_stokes_cm1(397.0, ex)), None, INK2),
        ("Liquid AIMD, band maximum", raw_max, None, C_AIMD),
        (r"Lab, technical mean $\pm$ s.d.", lab_cm1, lab_sd_cm1, C_LAB),
    ]
    fig, ax = plt.subplots(figsize=(5.2, 2.4))
    for i, (lab_txt, x, err, c) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.errorbar(x, y, xerr=err, fmt="o", ms=6, color=c, ecolor=c, elinewidth=1.4, capsize=3,
                    mec="white", mew=1.2, zorder=3)
        ax.text(x + (err or 0) + 25, y, f"{x:.0f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.set_xlabel("O–H stretch Raman shift (cm$^{-1}$)")
    ax.set_xlim(3150, 3900)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(fig_dir / "peak-ladder.pdf")
    plt.close(fig)

    # --- Figure S1: full AIMD spectrum (sampling check) -------------------
    fig, ax = plt.subplots(figsize=(5.2, 2.4))
    m = (nu > 200) & (nu <= NU_DISPLAY_MAX)
    ax.axvspan(oh_lo, oh_hi, color=C_AIMD, alpha=0.12, lw=0)
    ax.plot(nu[m], inten[m] / inten[m].max(), color=C_AIMD, lw=0.9)
    ax.axvline(1668, color=INK2, ls=":", lw=0.9)
    ax.text(1690, 0.85, "Nyquist at\n10 fs (archived)", fontsize=7.5, color=INK)
    ax.text(oh_lo + 30, 0.85, "O–H window", fontsize=7.5, color=INK)
    ax.set_xlim(200, NU_DISPLAY_MAX)
    ax.set_xlabel("Raman shift (cm$^{-1}$)")
    ax.set_ylabel("Norm. intensity")
    fig.tight_layout()
    fig.savefig(fig_dir / "aimd-full-spectrum.pdf")
    plt.close(fig)

    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
