"""Three-way compare smoke test using fixture TRAVIS CSV (no AIMD run)."""

import json
from pathlib import Path

from water_raman_theory.aimd.compare_liquid import compare_monomer_aimd_lab
from water_raman_theory.aimd.travis_stokes import travis_raman_to_stokes
from water_raman_theory.config import load_config

FIXTURES = Path(__file__).parent / "fixtures"
TRAVIS_CSV = FIXTURES / "travis_raman_oh_stretch.csv"


def _mini_series(tmp_path: Path) -> Path:
    series = tmp_path / "labseries"
    series.mkdir()
    csv = (FIXTURES / "water-raman-sample.csv").read_text()
    meta = json.loads((FIXTURES / "water-raman-sample.json").read_text())
    (series / "water-raman-fixture.csv").write_text(csv)
    (series / "water-raman-fixture.json").write_text(json.dumps(meta))
    (series / "labseries-summary.json").write_text(
        json.dumps({"series_id": "labseries", "by_replicate_kind": {"technical": {"n": 1}}})
    )
    return series


def test_compare_monomer_aimd_lab_figure(tmp_path):
    cfg = load_config()
    aimd = travis_raman_to_stokes(
        TRAVIS_CSV,
        excitation_nm=float(cfg["excitation_nm"]),
        em_grid_lo_nm=float(cfg["em_grid_lo_nm"]),
        em_grid_hi_nm=float(cfg["em_grid_hi_nm"]),
        em_grid_step_nm=float(cfg["em_grid_step_nm"]),
        oh_lo_cm1=float(cfg["aimd"]["oh_stretch_lo_cm1"]),
        oh_hi_cm1=float(cfg["aimd"]["oh_stretch_hi_cm1"]),
    )
    monomer = {
        "functional": "B3LYP",
        "basis": "def2-SVP",
        "frequencies_cm1": [1638.7, 3791.5, 3886.6],
        "raman_activities": [94.0, 1027.0, 508.0],
    }
    series = _mini_series(tmp_path)
    figs = tmp_path / "figures"
    comparison = compare_monomer_aimd_lab(
        monomer_theory=monomer,
        aimd_stokes=aimd,
        series_dir=series,
        cfg=cfg,
        figures_dir=figs,
    )
    assert Path(comparison["figure"]).exists()
    assert comparison["aimd"]["oh_band_max_cm1"] > 3000
    assert comparison["monomer"]["stretch_cm1"] > 3000
    # Liquid fixture band nearer lab/guide than gas monomer Em
    assert comparison["aimd"]["delta_lab_em_nm"] < comparison["monomer"]["delta_lab_em_nm"]
    assert comparison["aimd"]["delta_guide_em_nm"] < comparison["monomer"]["delta_guide_em_nm"]
