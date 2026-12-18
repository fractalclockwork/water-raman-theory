#!/usr/bin/env python3
"""Convert GROMACS .gro (32 waters) to CP2K XYZ + cell file."""

from __future__ import annotations

import argparse
from pathlib import Path


def gro_to_xyz(gro: Path, xyz: Path, cell: Path) -> None:
    lines = gro.read_text().splitlines()
    n = int(lines[1])
    atoms = []
    for line in lines[2 : 2 + n]:
        name = line[10:15].strip()
        x = float(line[20:28])
        y = float(line[28:36])
        z = float(line[36:44])
        if name.startswith("OW") or name == "O":
            sym = "O"
        elif name.startswith("HW") or name.startswith("H"):
            sym = "H"
        else:
            sym = name[0]
        atoms.append((sym, x, y, z))
    # .gro is nm; CP2K XYZ / ABC expect Å
    NM_TO_A = 10.0
    box = lines[2 + n].split()
    Lx = float(box[0]) * NM_TO_A
    Ly = float(box[1]) * NM_TO_A
    Lz = float(box[2]) * NM_TO_A
    out = [str(len(atoms)), f"from {gro.name} cell_A {Lx:.6f} {Ly:.6f} {Lz:.6f}"]
    for sym, x, y, z in atoms:
        out.append(
            f"{sym:2s} {x * NM_TO_A:16.10f} {y * NM_TO_A:16.10f} {z * NM_TO_A:16.10f}"
        )
    xyz.write_text("\n".join(out) + "\n")
    cell.write_text(f"{Lx:.10f} {Ly:.10f} {Lz:.10f}\n")
    print(f"Wrote {xyz} and {cell}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--gro", type=Path, required=True)
    p.add_argument("--xyz", type=Path, required=True)
    p.add_argument("--cell", type=Path, required=True)
    args = p.parse_args()
    gro_to_xyz(args.gro, args.xyz, args.cell)


if __name__ == "__main__":
    main()
