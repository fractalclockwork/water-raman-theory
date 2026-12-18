"""CLI entry points for fetch / DFT / compare."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from water_raman_theory.compare.overlay import compare_theory_to_lab
from water_raman_theory.compute.water_raman import run_water_raman_dft
from water_raman_theory.config import load_config, resolve_path
from water_raman_theory.fetch_lab import fetch_series
from water_raman_theory.io.lab import lab_series_dir
from water_raman_theory.io.theory import load_theory_result, write_json, write_theory_result


def fetch_lab_data_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch published spectrometer-lab water-raman series")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--series", type=str, default=None)
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    series = args.series or cfg["lab_series"]
    dest = resolve_path(cfg, "lab_dir") / series
    n = fetch_series(
        repo=cfg.get("lab_repo", "fractalclockwork/spectrometer-lab"),
        ref=cfg.get("lab_ref", "main"),
        experiment=cfg.get("lab_experiment", "water-raman"),
        series_id=series,
        dest=dest,
    )
    print(f"Fetched {n} files → {dest}")
    return 0


def run_water_dft_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run PySCF water DFT + Raman")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    print(f"Running {cfg['functional']}/{cfg['basis']} H2O DFT + Raman …")
    result = run_water_raman_dft(cfg)
    out = write_theory_result(resolve_path(cfg, "theory_dir"), result)
    print(f"Wrote {out}")
    print(f"Frequencies (cm⁻¹): {result['frequencies_cm1']}")
    print(f"Raman activities:   {result['raman_activities']}")
    print(f"Imaginary modes:    {result['n_imaginary']}")
    return 0


def compare_to_lab_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare raw theory Raman to lab + guide")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--theory", type=Path, default=None, help="Path to water_dft_result.json")
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    theory_path = args.theory or (resolve_path(cfg, "theory_dir") / "water_dft_result.json")
    if not theory_path.exists():
        print(f"Missing theory result: {theory_path}", file=sys.stderr)
        return 1
    theory = load_theory_result(theory_path)
    series = lab_series_dir(resolve_path(cfg, "lab_dir"), cfg["lab_series"])
    if not series.exists():
        print(f"Missing lab series: {series} (run fetch-lab-data first)", file=sys.stderr)
        return 1
    comparison = compare_theory_to_lab(theory, series, cfg, resolve_path(cfg, "figures_dir"))
    out = resolve_path(cfg, "theory_dir") / "comparison.json"
    write_json(out, comparison)
    print(f"Lab peak:     {comparison['lab_peak_nm_mean']:.2f} nm ({comparison['lab_stokes_cm1']:.1f} cm⁻¹)")
    print(
        f"Guide:        {comparison['guide_em_nm']:.2f} nm "
        f"({comparison['guide_stokes_cm1']:.1f} cm⁻¹)"
    )
    if comparison["theory_stretch_em_nm"] is not None:
        print(
            f"Theory stretch: {comparison['theory_stretch_cm1']:.1f} cm⁻¹ → "
            f"{comparison['theory_stretch_em_nm']:.2f} nm"
        )
        print(f"|Δlab|:       {comparison['mae_em_nm']:.2f} nm")
        print(f"|Δguide|:     {comparison['delta_guide_em_nm']:.2f} nm")
    print(f"Figure:       {comparison['figure']}")
    print(f"Wrote {out}")
    return 0
