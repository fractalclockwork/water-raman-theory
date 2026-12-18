"""Frozen water AIMD envelope reference (run 20261118T035557Z)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

WATER_ENVELOPE_RUN_ID = "20261118T035557Z"

# Headline metrics locked for the water liquid Raman match (stride-8 collect).
WATER_ENVELOPE_METRICS = {
    "run_id": WATER_ENVELOPE_RUN_ID,
    "status": "frozen",
    "science_collect": {
        "stride": 8,
        "dt_fs": 4.0,
        "nyquist_cm1": 4168.53,
        "oh_window_hit": True,
    },
    "lab_series": "20261103-1629",
    "excitation_nm": 350.0,
    "lab_peak_nm_mean": 395.2,
    "guide_em_nm": 397.0,
    "aimd": {
        "oh_band_max_cm1": 3322.1,
        "oh_band_max_em_nm": 396.050135420857,
        "delta_lab_em_nm": 0.8501354208569865,
        "delta_guide_em_nm": 0.9498645791430249,
        "oh_window_hit": True,
        "nu_max_cm1": 4168.53,
        "source_csv": "aimd/travis/spectrum_raman.csv",
    },
    "monomer": {
        "functional": "B3LYP",
        "basis": "def2-SVP",
        "stretch_cm1": 3791.4950106887413,
        "stretch_em_nm": 403.5523329991301,
        "delta_lab_em_nm": 8.352332999130113,
    },
    "artifacts": {
        "run_dir": f"data/runs/{WATER_ENVELOPE_RUN_ID}",
        "run_report": f"docs/runs/{WATER_ENVELOPE_RUN_ID}_water32_aimd.md",
        "comparison_liquid": "data/theory/comparison_liquid.json",
        "figure": "data/figures/water_raman_monomer_aimd_lab.png",
        "science_csv": "aimd/travis/spectrum_raman.csv",
    },
    "note": (
        "Frozen water envelope. Cite stride-8 only; archive_s20_* must not be cited. "
        "No empirical frequency scale."
    ),
}


def default_reference_path(repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[3]
    return root / "data" / "runs" / WATER_ENVELOPE_RUN_ID / "envelope_reference.json"


def write_envelope_reference(path: Path | str | None = None) -> Path:
    out = Path(path) if path else default_reference_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(WATER_ENVELOPE_METRICS, indent=2) + "\n")
    return out


def load_envelope_reference(path: Path | str | None = None) -> dict[str, Any]:
    p = Path(path) if path else default_reference_path()
    if p.is_file():
        return json.loads(p.read_text())
    return dict(WATER_ENVELOPE_METRICS)


def verify_comparison_against_envelope(
    comparison: dict[str, Any],
    *,
    reference: dict[str, Any] | None = None,
    em_tol_nm: float = 0.02,
) -> list[str]:
    """Return list of mismatch strings (empty if OK)."""
    ref = reference or load_envelope_reference()
    errs: list[str] = []
    aimd = comparison.get("aimd") or {}
    ref_a = ref.get("aimd") or {}
    checks = (
        ("oh_band_max_cm1", 0.5),
        ("oh_band_max_em_nm", em_tol_nm),
        ("delta_lab_em_nm", em_tol_nm),
        ("delta_guide_em_nm", em_tol_nm),
    )
    for key, tol in checks:
        if key not in aimd or key not in ref_a:
            errs.append(f"missing aimd.{key}")
            continue
        if abs(float(aimd[key]) - float(ref_a[key])) > tol:
            errs.append(f"aimd.{key}: got {aimd[key]}, expected {ref_a[key]} (±{tol})")
    if not bool(aimd.get("oh_window_hit", False)):
        errs.append("aimd.oh_window_hit must be true for frozen science collect")
    if abs(float(comparison.get("lab_peak_nm_mean", 0)) - float(ref["lab_peak_nm_mean"])) > em_tol_nm:
        errs.append("lab_peak_nm_mean mismatch")
    return errs
