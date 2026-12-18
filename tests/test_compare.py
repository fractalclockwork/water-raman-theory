"""Comparison overlay tests using fixture theory + mini lab series."""

import json
from pathlib import Path

from water_raman_theory.compare.overlay import compare_theory_to_lab
from water_raman_theory.config import load_config

FIXTURES = Path(__file__).parent / "fixtures"


def test_compare_writes_figure(tmp_path):
    series = tmp_path / "labseries"
    series.mkdir()
    # copy fixture as a technical run
    csv = (FIXTURES / "water-raman-sample.csv").read_text()
    meta = json.loads((FIXTURES / "water-raman-sample.json").read_text())
    (series / "water-raman-fixture.csv").write_text(csv)
    (series / "water-raman-fixture.json").write_text(json.dumps(meta))
    summary = {
        "series_id": "labseries",
        "by_replicate_kind": {"technical": {"n": 1, "peak_nm_mean": 396.0}},
    }
    (series / "labseries-summary.json").write_text(json.dumps(summary))

    theory = {
        "functional": "B3LYP",
        "basis": "def2-SVP",
        "frequencies_cm1": [1595.0, 3657.0, 3756.0],
        "raman_activities": [0.5, 2.0, 1.0],
    }
    cfg = load_config()
    figs = tmp_path / "figures"
    comparison = compare_theory_to_lab(theory, series, cfg, figs)
    assert Path(comparison["figure"]).exists()
    assert comparison["theory_stretch_em_nm"] is not None
    assert comparison["mae_em_nm"] is not None
