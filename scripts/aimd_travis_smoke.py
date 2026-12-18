#!/usr/bin/env python3
"""TRAVIS / Nyquist smoke path — no overnight AIMD required.

Validates answer files, science stride ≤8 (O–H Nyquist), and CSV globs.
Optionally runs fixture Stokes → three-way compare so post-process wiring is
exercised before a multi-day field collect.

Usage:
  uv run python scripts/aimd_travis_smoke.py
  uv run python scripts/aimd_travis_smoke.py --with-fixture-compare
  uv run python scripts/aimd_travis_smoke.py --require-csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from water_raman_theory.aimd.envelope import (
    WATER_ENVELOPE_RUN_ID,
    default_reference_path,
    load_envelope_reference,
    verify_comparison_against_envelope,
    write_envelope_reference,
)
from water_raman_theory.aimd.preflight import run_preflight
from water_raman_theory.config import load_config, resolve_path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=None)
    p.add_argument(
        "--travis-dir",
        type=Path,
        default=None,
        help="Default: aimd/travis",
    )
    p.add_argument("--stride", type=int, default=None, help="Planned Wannier stride")
    p.add_argument(
        "--require-csv",
        action="store_true",
        help="Fail if no TRAVIS spectrum CSV is found",
    )
    p.add_argument(
        "--with-fixture-compare",
        action="store_true",
        help="Also run fixture Stokes + three-way compare (writes under data/theory/)",
    )
    p.add_argument(
        "--verify-envelope",
        action="store_true",
        help="Verify data/theory/comparison_liquid.json against frozen envelope",
    )
    p.add_argument(
        "--write-envelope-reference",
        action="store_true",
        help="Write/refresh data/runs/<id>/envelope_reference.json",
    )
    args = p.parse_args(argv)

    root = _repo_root()
    cfg = load_config(args.config)
    aimd = cfg.get("aimd") or {}
    collect = aimd.get("raman_collect") or {}
    stride = int(args.stride or collect.get("stride", 8))
    md_dt = float(aimd.get("timestep_fs", 0.5))
    oh_hi = float(aimd.get("oh_stretch_hi_cm1", 3800.0))
    travis_dir = args.travis_dir or (root / "aimd" / "travis")

    if args.write_envelope_reference:
        out = write_envelope_reference(default_reference_path(root))
        print(f"Wrote envelope reference → {out}")

    print(f"=== AIMD TRAVIS smoke (water envelope {WATER_ENVELOPE_RUN_ID}) ===")
    result = run_preflight(
        travis_dir,
        stride=stride,
        md_timestep_fs=md_dt,
        oh_hi_cm1=oh_hi,
        max_stride=int(collect.get("max_stride", 8)),
        require_csv=bool(args.require_csv),
    )
    for c in result.checks:
        mark = "OK" if c["ok"] else "FAIL"
        print(f"  [{mark}] {c['name']}: {c['detail']}")

    if args.verify_envelope:
        ref = load_envelope_reference(default_reference_path(root))
        live = root / "data" / "theory" / "comparison_liquid.json"
        if not live.is_file():
            print(f"  [FAIL] envelope: missing {live}")
            result.ok = False
            result.errors.append(f"missing {live}")
        else:
            comparison = json.loads(live.read_text())
            errs = verify_comparison_against_envelope(comparison, reference=ref)
            if errs:
                result.ok = False
                for e in errs:
                    print(f"  [FAIL] envelope: {e}")
                    result.errors.append(e)
            else:
                print(
                    f"  [OK] envelope: {live} matches frozen "
                    f"{ref.get('run_id')} (Δlab={ref['aimd']['delta_lab_em_nm']:.2f} nm)"
                )

    if args.with_fixture_compare:
        from water_raman_theory.aimd.compare_liquid import compare_monomer_aimd_lab
        from water_raman_theory.aimd.travis_stokes import (
            travis_raman_to_stokes,
            write_aimd_stokes,
        )
        from water_raman_theory.io.theory import load_theory_result, write_json

        fixture = root / "tests" / "fixtures" / "travis_raman_oh_stretch.csv"
        stokes = travis_raman_to_stokes(
            fixture,
            excitation_nm=float(cfg["excitation_nm"]),
            em_grid_lo_nm=float(cfg["em_grid_lo_nm"]),
            em_grid_hi_nm=float(cfg["em_grid_hi_nm"]),
            em_grid_step_nm=float(cfg["em_grid_step_nm"]),
            oh_lo_cm1=float(aimd.get("oh_stretch_lo_cm1", 2800.0)),
            oh_hi_cm1=oh_hi,
        )
        # Smoke compare writes a fixture-tagged file; does not overwrite science JSON.
        smoke_stokes = resolve_path(cfg, "theory_dir") / "aimd_raman_stokes_smoke.json"
        write_aimd_stokes(stokes, smoke_stokes)
        monomer_path = resolve_path(cfg, "theory_dir") / "water_dft_result.json"
        if not monomer_path.is_file():
            print(f"  [FAIL] fixture-compare: missing {monomer_path}")
            result.ok = False
        else:
            series = (
                resolve_path(cfg, "lab_dir")
                / str(cfg.get("lab_experiment", "water-raman"))
                / str(cfg.get("lab_series", "20261103-1629"))
            )
            if not series.is_dir():
                print(f"  [FAIL] fixture-compare: missing lab series {series}")
                result.ok = False
            else:
                figs = resolve_path(cfg, "figures_dir")
                comparison = compare_monomer_aimd_lab(
                    monomer_theory=load_theory_result(monomer_path),
                    aimd_stokes=stokes,
                    series_dir=series,
                    cfg=cfg,
                    figures_dir=figs,
                )
                smoke_cmp = resolve_path(cfg, "theory_dir") / "comparison_liquid_smoke.json"
                write_json(smoke_cmp, comparison)
                print(f"  [OK] fixture-compare → {smoke_stokes.name}, {smoke_cmp.name}")

    if result.ok:
        print("=== smoke OK ===")
        return 0
    print("=== smoke FAILED ===", file=sys.stderr)
    for e in result.errors:
        print(f"  - {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
