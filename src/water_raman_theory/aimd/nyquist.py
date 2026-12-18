"""Nyquist limits for TRAVIS Raman polarizability sampling."""

from __future__ import annotations

# Speed of light (cm/s) for fs → cm⁻¹ conversion.
_C_CM_PER_S = 2.99792458e10


def nyquist_cm1(dt_fs: float) -> float:
    """Highest resolvable wavenumber (cm⁻¹) for sampling interval ``dt_fs``."""
    if dt_fs <= 0:
        raise ValueError(f"dt_fs must be positive, got {dt_fs}")
    # ν_max = 1 / (2 Δt c) with Δt in seconds
    return 1.0e15 / (2.0 * float(dt_fs) * _C_CM_PER_S)


def dt_fs_from_stride(stride: int, *, md_timestep_fs: float = 0.5) -> float:
    """Polarizability frame spacing from Wannier print stride and MD step."""
    if stride < 1:
        raise ValueError(f"stride must be ≥ 1, got {stride}")
    if md_timestep_fs <= 0:
        raise ValueError(f"md_timestep_fs must be positive, got {md_timestep_fs}")
    return float(stride) * float(md_timestep_fs)


def max_stride_for_oh(
    *,
    oh_hi_cm1: float = 3800.0,
    md_timestep_fs: float = 0.5,
) -> int:
    """Largest integer stride whose Nyquist still covers ``oh_hi_cm1``."""
    # Need 1e15 / (2 * stride * dt_md * c) ≥ oh_hi
    # stride ≤ 1e15 / (2 * oh_hi * dt_md * c)
    limit = 1.0e15 / (2.0 * float(oh_hi_cm1) * float(md_timestep_fs) * _C_CM_PER_S)
    return max(1, int(limit))  # floor


def oh_window_covered(
    dt_fs: float,
    *,
    oh_hi_cm1: float = 3800.0,
) -> bool:
    """True if Nyquist at ``dt_fs`` reaches the top of the O–H window."""
    return nyquist_cm1(dt_fs) >= float(oh_hi_cm1)
