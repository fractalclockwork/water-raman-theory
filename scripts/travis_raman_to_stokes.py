#!/usr/bin/env python3
"""Convert TRAVIS Raman CSV to Stokes Em spectrum JSON."""

from __future__ import annotations

import argparse
from pathlib import Path

from water_raman_theory.aimd.travis_stokes import travis_raman_to_stokes, write_aimd_stokes
from water_raman_theory.config import load_config, resolve_path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=None)
    p.add_argument("--travis-csv", type=Path, required=True)
    p.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output JSON (default: data/theory/aimd_raman_stokes.json)",
    )
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    aimd = cfg.get("aimd") or {}
    result = travis_raman_to_stokes(
        args.travis_csv,
        excitation_nm=float(cfg["excitation_nm"]),
        em_grid_lo_nm=float(cfg.get("em_grid_lo_nm", 380.0)),
        em_grid_hi_nm=float(cfg.get("em_grid_hi_nm", 420.0)),
        em_grid_step_nm=float(cfg.get("em_grid_step_nm", 0.5)),
        oh_lo_cm1=float(aimd.get("oh_stretch_lo_cm1", 2800.0)),
        oh_hi_cm1=float(aimd.get("oh_stretch_hi_cm1", 3800.0)),
    )
    out = args.out or (resolve_path(cfg, "theory_dir") / "aimd_raman_stokes.json")
    write_aimd_stokes(result, out)
    print(
        f"O–H band max: {result['oh_band_max_cm1']:.1f} cm⁻¹ → "
        f"{result['oh_band_max_em_nm']:.2f} nm"
    )
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
