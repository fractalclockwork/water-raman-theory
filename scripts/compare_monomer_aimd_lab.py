#!/usr/bin/env python3
"""Three-way compare: monomer DFT vs AIMD/TRAVIS vs lab."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from water_raman_theory.aimd.compare_liquid import compare_monomer_aimd_lab
from water_raman_theory.aimd.travis_stokes import travis_raman_to_stokes
from water_raman_theory.config import load_config, resolve_path
from water_raman_theory.io.lab import lab_series_dir
from water_raman_theory.io.theory import load_theory_result, write_json


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=None)
    p.add_argument("--theory", type=Path, default=None, help="Monomer water_dft_result.json")
    p.add_argument(
        "--aimd-stokes",
        type=Path,
        default=None,
        help="aimd_raman_stokes.json (or build from --travis-csv)",
    )
    p.add_argument("--travis-csv", type=Path, default=None)
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    theory_path = args.theory or (resolve_path(cfg, "theory_dir") / "water_dft_result.json")
    if not theory_path.exists():
        print(f"Missing monomer theory: {theory_path}", file=sys.stderr)
        return 1
    monomer = load_theory_result(theory_path)

    aimd_path = args.aimd_stokes or (resolve_path(cfg, "theory_dir") / "aimd_raman_stokes.json")
    if args.travis_csv is not None:
        aimd_cfg = cfg.get("aimd") or {}
        aimd = travis_raman_to_stokes(
            args.travis_csv,
            excitation_nm=float(cfg["excitation_nm"]),
            em_grid_lo_nm=float(cfg.get("em_grid_lo_nm", 380.0)),
            em_grid_hi_nm=float(cfg.get("em_grid_hi_nm", 420.0)),
            em_grid_step_nm=float(cfg.get("em_grid_step_nm", 0.5)),
            oh_lo_cm1=float(aimd_cfg.get("oh_stretch_lo_cm1", 2800.0)),
            oh_hi_cm1=float(aimd_cfg.get("oh_stretch_hi_cm1", 3800.0)),
        )
        write_json(aimd_path, aimd)
    elif aimd_path.exists():
        aimd = load_theory_result(aimd_path)
    else:
        print(
            f"Missing AIMD Stokes JSON ({aimd_path}); pass --travis-csv or run travis_raman_to_stokes.py",
            file=sys.stderr,
        )
        return 1

    series = lab_series_dir(resolve_path(cfg, "lab_dir"), cfg["lab_series"])
    if not series.exists():
        print(f"Missing lab series: {series}", file=sys.stderr)
        return 1

    comparison = compare_monomer_aimd_lab(
        monomer_theory=monomer,
        aimd_stokes=aimd,
        series_dir=series,
        cfg=cfg,
        figures_dir=resolve_path(cfg, "figures_dir"),
    )
    out = resolve_path(cfg, "theory_dir") / "comparison_liquid.json"
    write_json(out, comparison)
    print(f"Lab:     {comparison['lab_peak_nm_mean']:.2f} nm")
    print(f"Guide:   {comparison['guide_em_nm']:.2f} nm")
    m = comparison["monomer"]
    a = comparison["aimd"]
    print(
        f"Monomer: {m['stretch_cm1']:.1f} cm⁻¹ → {m['stretch_em_nm']:.2f} nm  "
        f"|Δlab|={m['delta_lab_em_nm']:.2f} nm"
    )
    oh_tag = "" if a.get("oh_window_hit", True) else " [NOT O–H — Nyquist/range]"
    print(
        f"AIMD:    {a['oh_band_max_cm1']:.1f} cm⁻¹ → {a['oh_band_max_em_nm']:.2f} nm  "
        f"|Δlab|={a['delta_lab_em_nm']:.2f} nm{oh_tag}"
    )
    print(f"Figure:  {comparison['figure']}")
    print(f"Wrote {out}")
    if comparison.get("note"):
        print(comparison["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
