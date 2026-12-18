"""TRAVIS answer-file / Nyquist / CSV-glob smoke checks (no CP2K required)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from water_raman_theory.aimd.nyquist import (
    dt_fs_from_stride,
    max_stride_for_oh,
    nyquist_cm1,
    oh_window_covered,
)

# Default science collect (run 20261118T035557Z)
DEFAULT_SCIENCE_STRIDE = 8
DEFAULT_MD_TIMESTEP_FS = 0.5
DEFAULT_OH_HI_CM1 = 3800.0

ANSWER_FILES = ("pol_answers.txt", "raman_answers.txt")
CSV_GLOBS = (
    "spectrum_raman.csv",
    "raman_spectrum_unpol_H2O.csv",
    "raman_spectrum_*H2O.csv",
)


@dataclass
class PreflightResult:
    ok: bool
    checks: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append({"name": name, "ok": ok, "detail": detail})
        if not ok:
            self.ok = False
            self.errors.append(f"{name}: {detail}")


def _noncomment_lines(path: Path) -> list[str]:
    lines: list[str] = []
    for raw in path.read_text().splitlines():
        s = raw.strip()
        if not s or s.startswith("!"):
            continue
        lines.append(s)
    return lines


def extract_frame_dt_fs(path: Path) -> float | None:
    """Find TRAVIS frame Δt (fs) from answer-file header comment or body."""
    text = path.read_text()
    m = re.search(r"(\d+(?:\.\d+)?)\s*fs", text, re.I)
    if m:
        return float(m.group(1))
    for line in _noncomment_lines(path):
        try:
            val = float(line)
        except ValueError:
            continue
        # TRAVIS frame times for this project are 4.0 (s8) or 10.0 (s20 archive)
        if val in (4.0, 10.0):
            return val
    return None


def glob_raman_csvs(travis_dir: Path) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for pattern in CSV_GLOBS:
        for p in sorted(travis_dir.glob(pattern)):
            if p.is_file() and p.resolve() not in seen:
                seen.add(p.resolve())
                found.append(p)
    return found


def run_preflight(
    travis_dir: Path | str,
    *,
    stride: int = DEFAULT_SCIENCE_STRIDE,
    md_timestep_fs: float = DEFAULT_MD_TIMESTEP_FS,
    oh_hi_cm1: float = DEFAULT_OH_HI_CM1,
    max_stride: int | None = None,
    require_csv: bool = False,
) -> PreflightResult:
    """
    Validate TRAVIS smoke prerequisites before a multi-day AIMD/field collect.

    Checks answer files, that the planned stride clears the O–H Nyquist window,
    and that spectrum CSV globs resolve (optional hard fail).
    """
    travis_dir = Path(travis_dir)
    result = PreflightResult(ok=True)
    if max_stride is None:
        max_stride = max_stride_for_oh(oh_hi_cm1=oh_hi_cm1, md_timestep_fs=md_timestep_fs)

    if not travis_dir.is_dir():
        result.add("travis_dir", False, f"missing directory {travis_dir}")
        return result
    result.add("travis_dir", True, str(travis_dir))

    for name in ANSWER_FILES:
        path = travis_dir / name
        if not path.is_file():
            result.add(f"answer:{name}", False, "missing")
            continue
        lines = _noncomment_lines(path)
        if len(lines) < 8:
            result.add(
                f"answer:{name}",
                False,
                f"too short ({len(lines)} non-comment lines); "
                "raman answers must cover prompts through start frame / write-input",
            )
            continue
        dt = extract_frame_dt_fs(path)
        detail = f"{len(lines)} lines"
        if dt is not None:
            detail += f"; frame Δt={dt:g} fs"
        result.add(f"answer:{name}", True, detail)

    dt_plan = dt_fs_from_stride(stride, md_timestep_fs=md_timestep_fs)
    nu = nyquist_cm1(dt_plan)
    covered = oh_window_covered(dt_plan, oh_hi_cm1=oh_hi_cm1)
    result.add(
        "nyquist",
        covered and stride <= max_stride,
        (
            f"stride={stride} → Δt={dt_plan:g} fs → Nyquist={nu:.1f} cm⁻¹; "
            f"need ≥ {oh_hi_cm1:g} cm⁻¹ (max stride {max_stride})"
        ),
    )

    # Reject archived coarse collect if answer files still say 10 fs
    for name in ANSWER_FILES:
        path = travis_dir / name
        if not path.is_file():
            continue
        dt = extract_frame_dt_fs(path)
        if dt is not None and not oh_window_covered(dt, oh_hi_cm1=oh_hi_cm1):
            result.add(
                f"answer_dt:{name}",
                False,
                f"frame Δt={dt:g} fs → Nyquist={nyquist_cm1(dt):.1f} cm⁻¹ "
                f"(below O–H; use stride ≤ {max_stride} / ≤4–5 fs)",
            )

    csvs = glob_raman_csvs(travis_dir)
    if csvs:
        result.add(
            "csv_glob",
            True,
            f"{len(csvs)} match(es): " + ", ".join(p.name for p in csvs[:5]),
        )
    else:
        result.add(
            "csv_glob",
            not require_csv,
            "no spectrum CSV yet (ok for pre-AIMD smoke; required after TRAVIS raman)",
        )

    return result
