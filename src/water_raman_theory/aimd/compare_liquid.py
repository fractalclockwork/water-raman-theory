"""Three-way compare: PySCF monomer vs AIMD/TRAVIS vs lab."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from water_raman_theory.convert.stokes import em_nm_to_stokes_cm1, modes_to_em_spectrum
from water_raman_theory.io.lab import load_technical_mean_spectrum
from water_raman_theory.io.theory import load_theory_result


def compare_monomer_aimd_lab(
    *,
    monomer_theory: dict[str, Any],
    aimd_stokes: dict[str, Any],
    series_dir: Path | str,
    cfg: dict[str, Any],
    figures_dir: Path | str,
) -> dict[str, Any]:
    """Overlay lab + monomer sticks + AIMD Stokes; write metrics (no freq scaling)."""
    series_dir = Path(series_dir)
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    excitation_nm = float(cfg.get("excitation_nm", 350.0))
    guide_nm = float(cfg.get("guide_em_nm", 397.0))
    guide_stokes = float(em_nm_to_stokes_cm1(guide_nm, excitation_nm))
    lab = load_technical_mean_spectrum(series_dir, replicate_kinds=("technical",))
    lab_peak_nm = float(lab["peak_nm_mean"])
    lab_stokes = float(em_nm_to_stokes_cm1(lab_peak_nm, lab.get("excitation_nm") or excitation_nm))

    mono = modes_to_em_spectrum(
        monomer_theory.get("frequencies_cm1") or [],
        monomer_theory.get("raman_activities")
        or [1.0] * len(monomer_theory.get("frequencies_cm1") or []),
        excitation_nm=excitation_nm,
        grid_lo_nm=float(cfg.get("em_grid_lo_nm", 380.0)),
        grid_hi_nm=float(cfg.get("em_grid_hi_nm", 420.0)),
        grid_step_nm=float(cfg.get("em_grid_step_nm", 0.5)),
        fwhm_nm=float(cfg.get("broadening_fwhm_nm", 10.0)),
    )
    stretch = [
        (f, a, e)
        for f, a, e in zip(mono["frequencies_cm1"], mono["activities_norm"], mono["em_nm"])
        if f > 2000.0
    ]
    if stretch:
        best = max(stretch, key=lambda t: t[1])
        mono_cm1, _, mono_em = best
    else:
        mono_cm1 = mono_em = None

    aimd_em = float(aimd_stokes["oh_band_max_em_nm"])
    aimd_cm1 = float(aimd_stokes["oh_band_max_cm1"])

    fig, ax = plt.subplots(figsize=(9, 5))
    wl = np.asarray(lab["wavelength_nm"], dtype=float)
    resid = np.asarray(lab["residual"], dtype=float)
    resid_n = resid / (np.max(np.abs(resid)) or 1.0)
    ax.plot(wl, resid_n, color="#1f4e79", lw=2, label="Lab continuum residual (tech. mean)")

    g = np.asarray(mono["grid_nm"], dtype=float)
    s = np.asarray(mono["spectrum"], dtype=float)
    if np.max(s) > 0:
        s = s / np.max(s)
    ax.plot(g, s, color="#c45c26", lw=2, label="Monomer DFT (raw harmonic)")

    ag = np.asarray(aimd_stokes["grid_nm"], dtype=float)
    asp = np.asarray(aimd_stokes["spectrum"], dtype=float)
    if np.max(asp) > 0:
        asp = asp / np.max(asp)
    ax.plot(ag, asp, color="#2a9d8f", lw=2, label="AIMD+TRAVIS (liquid)")

    ax.axvline(guide_nm, color="gray", ls="--", lw=1, label=f"Guide {guide_nm:.0f} nm")
    ax.axvline(lab_peak_nm, color="#1f4e79", ls=":", lw=1, label=f"Lab peak {lab_peak_nm:.1f} nm")
    if mono_em is not None:
        ax.axvline(mono_em, color="#c45c26", ls=":", lw=1, alpha=0.7)
    ax.axvline(aimd_em, color="#2a9d8f", ls=":", lw=1, alpha=0.7)

    ax.set_xlabel("Emission wavelength (nm)")
    ax.set_ylabel("Normalized intensity")
    ax.set_title(
        f"Monomer vs AIMD vs lab ({series_dir.name}, Ex {excitation_nm:.0f} nm)"
    )
    ax.set_xlim(float(cfg.get("em_grid_lo_nm", 380.0)), float(cfg.get("em_grid_hi_nm", 420.0)))
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig_path = figures_dir / "water_raman_monomer_aimd_lab.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    comparison = {
        "lab_series": series_dir.name,
        "excitation_nm": excitation_nm,
        "lab_peak_nm_mean": lab_peak_nm,
        "lab_stokes_cm1": lab_stokes,
        "guide_em_nm": guide_nm,
        "guide_stokes_cm1": guide_stokes,
        "monomer": {
            "functional": monomer_theory.get("functional"),
            "basis": monomer_theory.get("basis"),
            "stretch_cm1": mono_cm1,
            "stretch_em_nm": mono_em,
            "delta_lab_em_nm": abs(mono_em - lab_peak_nm) if mono_em is not None else None,
            "delta_guide_em_nm": abs(mono_em - guide_nm) if mono_em is not None else None,
            "delta_lab_stokes_cm1": abs(mono_cm1 - lab_stokes) if mono_cm1 is not None else None,
        },
        "aimd": {
            "oh_band_max_cm1": aimd_cm1,
            "oh_band_max_em_nm": aimd_em,
            "source_csv": aimd_stokes.get("source_csv"),
            "oh_window_hit": bool(aimd_stokes.get("oh_window_hit", True)),
            "oh_window_cm1": aimd_stokes.get("oh_window_cm1"),
            "nu_max_cm1": aimd_stokes.get("nu_max_cm1"),
            "delta_lab_em_nm": abs(aimd_em - lab_peak_nm),
            "delta_guide_em_nm": abs(aimd_em - guide_nm),
            "delta_lab_stokes_cm1": abs(aimd_cm1 - lab_stokes),
            "delta_guide_stokes_cm1": abs(aimd_cm1 - guide_stokes),
        },
        "monomer_vs_aimd_stokes_cm1": (
            abs(mono_cm1 - aimd_cm1) if mono_cm1 is not None else None
        ),
        "monomer_vs_aimd_em_nm": (abs(mono_em - aimd_em) if mono_em is not None else None),
        "figure": str(fig_path),
        "note": (
            "Monomer = gas-phase harmonic PySCF; AIMD = CP2K+TRAVIS liquid Raman. "
            "No empirical frequency scale applied."
            + (
                " AIMD O–H window empty (spectrum Nyquist below stretch); "
                "reported AIMD peak is global max, not O–H."
                if not aimd_stokes.get("oh_window_hit", True)
                else ""
            )
        ),
    }
    return comparison
