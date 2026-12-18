"""Nyquist helpers and TRAVIS smoke preflight (no CP2K/TRAVIS binary)."""

from pathlib import Path

import pytest

from water_raman_theory.aimd.nyquist import (
    dt_fs_from_stride,
    max_stride_for_oh,
    nyquist_cm1,
    oh_window_covered,
)
from water_raman_theory.aimd.preflight import extract_frame_dt_fs, glob_raman_csvs, run_preflight

ROOT = Path(__file__).resolve().parents[1]
TRAVIS = ROOT / "aimd" / "travis"


def test_nyquist_stride8_covers_oh():
    dt = dt_fs_from_stride(8, md_timestep_fs=0.5)
    assert dt == pytest.approx(4.0)
    nu = nyquist_cm1(dt)
    assert nu == pytest.approx(4169.55, abs=0.5)
    assert oh_window_covered(dt, oh_hi_cm1=3800.0)


def test_nyquist_stride20_misses_oh():
    dt = dt_fs_from_stride(20, md_timestep_fs=0.5)
    assert dt == pytest.approx(10.0)
    assert nyquist_cm1(dt) == pytest.approx(1667.82, abs=0.5)
    assert not oh_window_covered(dt, oh_hi_cm1=3800.0)


def test_max_stride_for_oh_is_eight():
    assert max_stride_for_oh(oh_hi_cm1=3800.0, md_timestep_fs=0.5) == 8


def test_answer_files_declare_4fs():
    assert TRAVIS.is_dir()
    for name in ("pol_answers.txt", "raman_answers.txt"):
        dt = extract_frame_dt_fs(TRAVIS / name)
        assert dt == pytest.approx(4.0)


def test_preflight_science_collect_ok():
    result = run_preflight(TRAVIS, stride=8, require_csv=False)
    assert result.ok, result.errors


def test_preflight_rejects_coarse_stride():
    result = run_preflight(TRAVIS, stride=20, require_csv=False)
    assert not result.ok
    assert any(c["name"] == "nyquist" and not c["ok"] for c in result.checks)


def test_csv_glob_finds_science_spectrum():
    csvs = glob_raman_csvs(TRAVIS)
    names = {p.name for p in csvs}
    assert "spectrum_raman.csv" in names or "raman_spectrum_unpol_H2O.csv" in names
