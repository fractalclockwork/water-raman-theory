"""PySCF water DFT smoke tests (slower)."""

import pytest

from water_raman_theory.compute.water_raman import run_water_raman_dft


@pytest.mark.slow
def test_water_dft_three_real_modes():
    result = run_water_raman_dft(
        {
            "functional": "B3LYP",
            "basis": "def2-SVP",
            "charge": 0,
            "spin": 0,
            "conv_tol": 1e-7,
            "opt_maxsteps": 50,
        }
    )
    assert result["n_imaginary"] == 0
    assert result["n_real_modes"] == 3
    stretches = [f for f in result["frequencies_cm1"] if f > 2000]
    assert len(stretches) >= 2
    assert all(3000 <= f <= 4000 for f in stretches)
    assert len(result["raman_activities"]) == len(result["frequencies_cm1"])
    assert any(a > 0 for a in result["raman_activities"])
