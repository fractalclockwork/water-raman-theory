"""Smoke tests for TRAVIS CSV → Stokes bridge (no CP2K required)."""

from pathlib import Path

import pytest

from water_raman_theory.aimd.travis_stokes import load_travis_raman_csv, travis_raman_to_stokes
from water_raman_theory.convert.stokes import stokes_cm1_to_em_nm

FIXTURE = Path(__file__).parent / "fixtures" / "travis_raman_oh_stretch.csv"


def test_load_travis_fixture():
    spec = load_travis_raman_csv(FIXTURE)
    assert len(spec["wavenumber_cm1"]) > 10
    assert spec["wavenumber_cm1"][0] < spec["wavenumber_cm1"][-1]


def test_travis_oh_band_maps_near_guide():
    out = travis_raman_to_stokes(
        FIXTURE,
        excitation_nm=350.0,
        em_grid_lo_nm=380.0,
        em_grid_hi_nm=420.0,
        em_grid_step_nm=0.5,
        oh_lo_cm1=2800.0,
        oh_hi_cm1=3800.0,
    )
    assert out["oh_band_max_cm1"] == pytest.approx(3400.0, abs=10.0)
    expected_em = stokes_cm1_to_em_nm(out["oh_band_max_cm1"], 350.0)
    assert out["oh_band_max_em_nm"] == pytest.approx(expected_em, abs=0.05)
    assert abs(out["oh_band_max_em_nm"] - 397.0) < 2.0
    assert len(out["grid_nm"]) == len(out["spectrum"])
    assert max(out["spectrum"]) == pytest.approx(1.0)
