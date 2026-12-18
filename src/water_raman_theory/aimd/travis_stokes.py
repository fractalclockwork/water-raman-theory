"""Convert TRAVIS Raman CSV (cm⁻¹) to Stokes Em spectrum at lab excitation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from water_raman_theory.convert.stokes import stokes_cm1_to_em_nm
from water_raman_theory.io.theory import write_json


def load_travis_raman_csv(path: Path | str) -> dict[str, np.ndarray]:
    """
    Load TRAVIS Raman spectrum CSV.

    Accepts either:
    - two columns: wavenumber_cm-1, intensity
    - TRAVIS-like header lines starting with '#' then two numeric columns
    """
    path = Path(path)
    rows: list[list[float]] = []
    for line in path.read_text().splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.lower().startswith("wavenumber"):
            continue
        # semicolon or comma or whitespace
        if ";" in s:
            parts = s.replace(",", ".").split(";")
        elif "," in s:
            parts = s.split(",")
        else:
            parts = s.split()
        if len(parts) < 2:
            continue
        try:
            rows.append([float(parts[0]), float(parts[1])])
        except ValueError:
            continue
    if not rows:
        raise ValueError(f"No numeric spectrum rows in {path}")
    arr = np.asarray(rows, dtype=float)
    return {"wavenumber_cm1": arr[:, 0], "intensity": arr[:, 1]}


def travis_raman_to_stokes(
    travis_csv: Path | str,
    *,
    excitation_nm: float,
    em_grid_lo_nm: float,
    em_grid_hi_nm: float,
    em_grid_step_nm: float,
    oh_lo_cm1: float = 2800.0,
    oh_hi_cm1: float = 3800.0,
) -> dict[str, Any]:
    """Map TRAVIS Raman I(ν̃) onto an Em-nm grid via Stokes conversion."""
    spec = load_travis_raman_csv(travis_csv)
    nu = spec["wavenumber_cm1"]
    inten = spec["intensity"]
    # Keep physically Stokes-accessible region for Ex ~350 nm (ν̃ < ~1/λ_ex)
    max_nu = 1.0e7 / excitation_nm - 50.0
    mask = (nu > 50.0) & (nu < max_nu)
    nu = nu[mask]
    inten = inten[mask]
    if nu.size == 0:
        raise ValueError("No wavenumbers in Stokes-accessible range")

    em = np.asarray(stokes_cm1_to_em_nm(nu, excitation_nm), dtype=float)
    # Interpolate intensity onto uniform Em grid (lab window)
    grid = np.arange(em_grid_lo_nm, em_grid_hi_nm + 0.5 * em_grid_step_nm, em_grid_step_nm)
    # Sort by Em for interpolation
    order = np.argsort(em)
    em_s, inten_s = em[order], inten[order]
    # Drop duplicate Em
    uniq_em, uniq_idx = np.unique(em_s, return_index=True)
    inten_u = inten_s[uniq_idx]
    spectrum = np.interp(grid, uniq_em, inten_u, left=0.0, right=0.0)
    if np.max(spectrum) > 0:
        spectrum = spectrum / np.max(spectrum)

    oh = (nu >= oh_lo_cm1) & (nu <= oh_hi_cm1)
    oh_window_hit = bool(np.any(oh) and np.max(inten[oh]) > 0)
    if oh_window_hit:
        i_max = int(np.argmax(inten[oh]))
        band_cm1 = float(nu[oh][i_max])
        band_em = float(stokes_cm1_to_em_nm(band_cm1, excitation_nm))
        band_intensity = float(inten[oh][i_max])
    else:
        # Nyquist / range shortfall: report global max, do not label as O–H.
        i_max = int(np.argmax(inten))
        band_cm1 = float(nu[i_max])
        band_em = float(em[i_max])
        band_intensity = float(inten[i_max])

    return {
        "source_csv": str(travis_csv),
        "excitation_nm": excitation_nm,
        "wavenumber_cm1": nu.tolist(),
        "intensity": inten.tolist(),
        "em_nm": em.tolist(),
        "grid_nm": grid.tolist(),
        "spectrum": spectrum.tolist(),
        "oh_band_max_cm1": band_cm1,
        "oh_band_max_em_nm": band_em,
        "oh_band_max_intensity": band_intensity,
        "oh_window_cm1": [oh_lo_cm1, oh_hi_cm1],
        "oh_window_hit": oh_window_hit,
        "nu_max_cm1": float(np.max(nu)),
    }


def write_aimd_stokes(result: dict[str, Any], out_path: Path | str) -> Path:
    return write_json(out_path, result)
