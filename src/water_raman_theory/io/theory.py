"""Persist and load theory artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_json(path: Path | str, data: dict[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    return path


def write_theory_result(theory_dir: Path | str, result: dict[str, Any]) -> Path:
    theory_dir = Path(theory_dir)
    theory_dir.mkdir(parents=True, exist_ok=True)
    out = theory_dir / "water_dft_result.json"
    write_json(out, result)
    xyz = theory_dir / "water_optimized.xyz"
    atoms = result.get("atoms") or []
    coords = result.get("coords_angstrom") or []
    lines = [str(len(atoms)), "B3LYP optimized H2O"]
    for a, c in zip(atoms, coords):
        lines.append(f"{a:2s} {c[0]:16.10f} {c[1]:16.10f} {c[2]:16.10f}")
    xyz.write_text("\n".join(lines) + "\n")
    return out


def load_theory_result(path: Path | str) -> dict[str, Any]:
    with Path(path).open() as f:
        return json.load(f)
