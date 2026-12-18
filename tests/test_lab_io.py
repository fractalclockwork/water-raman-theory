"""Lab I/O and peak extraction tests."""

from pathlib import Path

import pytest

from water_raman_theory.convert.stokes import em_nm_to_stokes_cm1
from water_raman_theory.io.lab import (
    continuum_residual,
    extract_peak_nm,
    load_lab_csv,
    load_lab_run_json,
    peak_to_stokes,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_csv_and_peak_near_395():
    spec = load_lab_csv(FIXTURES / "water-raman-sample.csv")
    assert spec["wavelength_nm"][0] == 380.0
    residual = continuum_residual(spec["wavelength_nm"], spec["corrected"])
    peak_nm = float(spec["wavelength_nm"][residual.argmax()])
    assert 390.0 <= peak_nm <= 400.0


def test_extract_peak_from_json():
    meta = load_lab_run_json(FIXTURES / "water-raman-sample.json")
    peak = extract_peak_nm(meta)
    assert peak == pytest.approx(396.0)
    assert abs(peak - 395.0) <= 5.0
    stokes = peak_to_stokes(peak, 350.0)
    assert stokes == pytest.approx(em_nm_to_stokes_cm1(396.0, 350.0))
    assert 3200 < stokes < 3600
