"""Frozen water envelope reference stays aligned with comparison_liquid.json."""

import json
from pathlib import Path

from water_raman_theory.aimd.envelope import (
    WATER_ENVELOPE_RUN_ID,
    default_reference_path,
    load_envelope_reference,
    verify_comparison_against_envelope,
)

ROOT = Path(__file__).resolve().parents[1]


def test_envelope_reference_file_exists():
    path = default_reference_path(ROOT)
    assert path.is_file(), f"missing frozen reference {path}"
    ref = load_envelope_reference(path)
    assert ref["run_id"] == WATER_ENVELOPE_RUN_ID
    assert ref["status"] == "frozen"
    assert ref["aimd"]["oh_window_hit"] is True


def test_comparison_liquid_matches_frozen_envelope():
    live = ROOT / "data" / "theory" / "comparison_liquid.json"
    assert live.is_file()
    comparison = json.loads(live.read_text())
    errs = verify_comparison_against_envelope(comparison)
    assert not errs, errs
    assert comparison.get("envelope_run_id") == WATER_ENVELOPE_RUN_ID
    assert comparison.get("envelope_status") == "frozen"
    assert not str(comparison["aimd"]["source_csv"]).startswith("/work/")
