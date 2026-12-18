"""Stokes Raman wavelength conversions and stick → Em spectrum."""

from __future__ import annotations

from typing import Sequence

import numpy as np


def stokes_cm1_to_em_nm(delta_cm1: float | np.ndarray, excitation_nm: float) -> float | np.ndarray:
    """Convert Stokes shift (cm⁻¹) to emission wavelength (nm)."""
    inv = 1.0 / excitation_nm - np.asarray(delta_cm1, dtype=float) / 1.0e7
    if np.any(inv <= 0):
        raise ValueError("Stokes shift too large for given excitation wavelength")
    result = 1.0 / inv
    if np.isscalar(delta_cm1):
        return float(result)
    return result


def em_nm_to_stokes_cm1(em_nm: float | np.ndarray, excitation_nm: float) -> float | np.ndarray:
    """Convert emission wavelength (nm) to Stokes shift (cm⁻¹)."""
    result = 1.0e7 * (1.0 / excitation_nm - 1.0 / np.asarray(em_nm, dtype=float))
    if np.isscalar(em_nm):
        return float(result)
    return result


def gaussian_broaden(
    grid_nm: np.ndarray,
    centers_nm: Sequence[float],
    amplitudes: Sequence[float],
    fwhm_nm: float,
) -> np.ndarray:
    """Sum of Gaussians on an Em wavelength grid."""
    sigma = fwhm_nm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
    spectrum = np.zeros_like(grid_nm, dtype=float)
    for c, a in zip(centers_nm, amplitudes):
        spectrum += float(a) * np.exp(-0.5 * ((grid_nm - float(c)) / sigma) ** 2)
    return spectrum


def modes_to_em_spectrum(
    frequencies_cm1: Sequence[float],
    activities: Sequence[float],
    excitation_nm: float,
    grid_lo_nm: float,
    grid_hi_nm: float,
    grid_step_nm: float,
    fwhm_nm: float,
) -> dict:
    """Map raw vibrational modes to Stokes Em sticks and a broadened spectrum.

    Frequencies are used as computed (no empirical scale or liquid shift).
    """
    freqs = np.asarray(frequencies_cm1, dtype=float)
    acts = np.asarray(activities, dtype=float)
    if acts.shape != freqs.shape:
        raise ValueError("activities length must match frequencies_cm1")
    mask = freqs > 50.0  # drop near-zero / translational remnants
    freqs = freqs[mask]
    acts = acts[mask]
    if acts.size and np.max(acts) > 0:
        acts = acts / np.max(acts)
    em_nm = stokes_cm1_to_em_nm(freqs, excitation_nm)
    grid = np.arange(grid_lo_nm, grid_hi_nm + 0.5 * grid_step_nm, grid_step_nm)
    spectrum = gaussian_broaden(grid, em_nm, acts, fwhm_nm)
    return {
        "frequencies_cm1": freqs.tolist(),
        "activities_norm": acts.tolist(),
        "em_nm": np.asarray(em_nm, dtype=float).tolist(),
        "grid_nm": grid.tolist(),
        "spectrum": spectrum.tolist(),
    }
