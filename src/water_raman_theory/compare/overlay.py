"""Compare DFT Raman sticks to lab water-Raman spectrum."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from water_raman_theory.convert.stokes import em_nm_to_stokes_cm1, modes_to_em_spectrum, stokes_cm1_to_em_nm
from water_raman_theory.io.lab import load_technical_mean_spectrum


def evaluate_theory_vs_references(
    *,
    theory: dict[str, Any],
    lab: dict[str, Any],
    excitation_nm: float,
    guide_nm: float,
    fwhm_nm: float,
    grid_lo_nm: float,
    grid_hi_nm: float,
    grid_step_nm: float,
) -> dict[str, Any]:
    """Score raw theory against lab peak and literature/instrument guide."""
    lab_peak_nm = float(lab["peak_nm_mean"])
    lab_ex = float(lab.get("excitation_nm") or excitation_nm)
    lab_stokes = float(em_nm_to_stokes_cm1(lab_peak_nm, lab_ex))
    guide_stokes = float(em_nm_to_stokes_cm1(guide_nm, excitation_nm))

    freqs = theory.get("frequencies_cm1") or []
    acts = theory.get("raman_activities") or [1.0] * len(freqs)
    synth = modes_to_em_spectrum(
        freqs,
        acts,
        excitation_nm=excitation_nm,
        grid_lo_nm=grid_lo_nm,
        grid_hi_nm=grid_hi_nm,
        grid_step_nm=grid_step_nm,
        fwhm_nm=fwhm_nm,
    )

    stretch_candidates = [
        (f, a, float(stokes_cm1_to_em_nm(f, excitation_nm)))
        for f, a in zip(synth["frequencies_cm1"], synth["activities_norm"])
        if f > 2000.0
    ]
    if stretch_candidates:
        best = max(stretch_candidates, key=lambda t: t[1])
        theory_stretch_cm1, theory_stretch_act, theory_stretch_em = best
        closest = min(stretch_candidates, key=lambda t: abs(t[2] - lab_peak_nm))
    else:
        theory_stretch_cm1 = theory_stretch_act = theory_stretch_em = None
        closest = None

    return {
        "lab_peak_nm_mean": lab_peak_nm,
        "lab_stokes_cm1": lab_stokes,
        "guide_em_nm": guide_nm,
        "guide_stokes_cm1": guide_stokes,
        "theory_functional": theory.get("functional"),
        "theory_basis": theory.get("basis"),
        "fwhm_nm": fwhm_nm,
        "theory_modes": [
            {
                "frequency_cm1": f,
                "raman_activity_norm": a,
                "em_nm": e,
            }
            for f, a, e in zip(
                synth["frequencies_cm1"],
                synth["activities_norm"],
                synth["em_nm"],
            )
        ],
        "theory_stretch_cm1": theory_stretch_cm1,
        "theory_stretch_em_nm": theory_stretch_em,
        "theory_stretch_activity_norm": theory_stretch_act,
        "closest_stretch_cm1": closest[0] if closest else None,
        "closest_stretch_em_nm": closest[2] if closest else None,
        "mae_em_nm": abs(theory_stretch_em - lab_peak_nm) if theory_stretch_em is not None else None,
        "mae_stokes_cm1": abs(theory_stretch_cm1 - lab_stokes) if theory_stretch_cm1 is not None else None,
        "delta_guide_em_nm": abs(theory_stretch_em - guide_nm) if theory_stretch_em is not None else None,
        "delta_guide_stokes_cm1": (
            abs(theory_stretch_cm1 - guide_stokes) if theory_stretch_cm1 is not None else None
        ),
        "synth": synth,
    }


def compare_theory_to_lab(
    theory: dict[str, Any],
    series_dir: Path | str,
    cfg: dict[str, Any],
    figures_dir: Path | str,
) -> dict[str, Any]:
    """Overlay raw DFT Stokes spectrum on lab residual; metrics vs lab + guide."""
    series_dir = Path(series_dir)
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    excitation_nm = float(cfg.get("excitation_nm", 350.0))
    guide_nm = float(cfg.get("guide_em_nm", 397.0))
    lab = load_technical_mean_spectrum(series_dir, replicate_kinds=("technical",))

    variant = evaluate_theory_vs_references(
        theory=theory,
        lab=lab,
        excitation_nm=excitation_nm,
        guide_nm=guide_nm,
        fwhm_nm=float(cfg.get("broadening_fwhm_nm", 10.0)),
        grid_lo_nm=float(cfg.get("em_grid_lo_nm", 380.0)),
        grid_hi_nm=float(cfg.get("em_grid_hi_nm", 420.0)),
        grid_step_nm=float(cfg.get("em_grid_step_nm", 0.5)),
    )
    synth = variant["synth"]
    lab_peak_nm = variant["lab_peak_nm_mean"]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    wl = np.asarray(lab["wavelength_nm"], dtype=float)
    resid = np.asarray(lab["residual"], dtype=float)
    resid_norm = resid / (np.max(np.abs(resid)) or 1.0)
    ax.plot(wl, resid_norm, color="#1f4e79", lw=2, label="Lab continuum residual (tech. mean)")

    grid = np.asarray(synth["grid_nm"], dtype=float)
    spectrum = np.asarray(synth["spectrum"], dtype=float)
    if np.max(spectrum) > 0:
        spectrum = spectrum / np.max(spectrum)
    ax.plot(grid, spectrum, color="#c45c26", lw=2, label="DFT Stokes (raw harmonic)")

    for em, act in zip(synth["em_nm"], synth["activities_norm"]):
        ax.vlines(em, 0.0, act, colors="#c45c26", alpha=0.45, lw=1.5)

    ax.axvline(guide_nm, color="gray", ls="--", lw=1, label=f"Guide {guide_nm:.0f} nm")
    ax.axvline(lab_peak_nm, color="#1f4e79", ls=":", lw=1, label=f"Lab peak {lab_peak_nm:.1f} nm")
    ax.set_xlabel("Emission wavelength (nm)")
    ax.set_ylabel("Normalized intensity")
    ax.set_title(f"Water Raman: DFT vs lab series {series_dir.name} (Ex {excitation_nm:.0f} nm)")
    ax.set_xlim(float(cfg.get("em_grid_lo_nm", 380.0)), float(cfg.get("em_grid_hi_nm", 420.0)))
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig_path = figures_dir / "water_raman_theory_vs_lab.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    comparison = {k: v for k, v in variant.items() if k != "synth"}
    comparison.update(
        {
            "lab_series": series_dir.name,
            "excitation_nm": excitation_nm,
            "lab_n_technical": lab["n_runs"],
            "figure": str(fig_path),
            "note": (
                "Raw gas-phase harmonic DFT (no empirical frequency scale or liquid shift). "
                "Offset vs liquid lab/guide is expected; see docs/THEORY.md."
            ),
        }
    )
    return comparison
