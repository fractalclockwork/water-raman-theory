"""Stokes conversion unit tests."""

import pytest

from water_raman_theory.convert.stokes import (
    em_nm_to_stokes_cm1,
    modes_to_em_spectrum,
    stokes_cm1_to_em_nm,
)


def test_stokes_3400_maps_near_397():
    """Literature/instrument guide: ~3400 cm⁻¹ at Ex 350 nm → ~397 nm."""
    em = stokes_cm1_to_em_nm(3400.0, 350.0)
    assert em == pytest.approx(397.3, abs=0.2)


def test_round_trip():
    em = stokes_cm1_to_em_nm(3400.0, 350.0)
    back = em_nm_to_stokes_cm1(em, 350.0)
    assert back == pytest.approx(3400.0, abs=1e-6)


def test_modes_to_em_spectrum_uses_raw_frequencies():
    out = modes_to_em_spectrum(
        [1595.0, 3657.0, 3756.0],
        [0.2, 1.0, 0.5],
        excitation_nm=350.0,
        grid_lo_nm=380.0,
        grid_hi_nm=420.0,
        grid_step_nm=0.5,
        fwhm_nm=10.0,
    )
    assert len(out["em_nm"]) == 3
    assert len(out["grid_nm"]) == len(out["spectrum"])
    assert max(out["activities_norm"]) == pytest.approx(1.0)
    # Raw freqs unchanged (no empirical scale/shift)
    assert out["frequencies_cm1"][1] == pytest.approx(3657.0)
    stretch_em = [e for f, e in zip(out["frequencies_cm1"], out["em_nm"]) if f > 3000]
    assert stretch_em
    assert all(390 <= e <= 410 for e in stretch_em)
