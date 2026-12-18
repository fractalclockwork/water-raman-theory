#!/usr/bin/env python3
"""Build a 32-water cubic box at ~1 g/cm³ for GROMACS / CP2K.

Density justification: liquid water ~1 g cm⁻³.
N=32: educational AIMD box (docs/AIMD_LIQUID_RAMAN.md).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

N_WATER = 32
DENSITY_G_CM3 = 1.0
MOLAR_MASS = 18.01528  # g/mol
N_A = 6.02214076e23

# Gas-phase-like monomer geometry (Å), O at origin then translated
_MONOMER = np.array(
    [
        [0.00000, 0.00000, 0.11730],  # O
        [0.00000, 0.75720, -0.46920],  # H
        [0.00000, -0.75720, -0.46920],  # H
    ]
)


def box_length_angstrom(n_water: int = N_WATER, density: float = DENSITY_G_CM3) -> float:
    mass_g = n_water * MOLAR_MASS / N_A
    vol_cm3 = mass_g / density
    vol_a3 = vol_cm3 * 1.0e24
    return float(vol_a3 ** (1.0 / 3.0))


def pack_waters(n_water: int = N_WATER, seed: int = 42) -> tuple[np.ndarray, float]:
    rng = np.random.default_rng(seed)
    L = box_length_angstrom(n_water)
    # Simple grid then jitter
    n_side = math.ceil(n_water ** (1.0 / 3.0))
    spacing = L / n_side
    centers = []
    for ix in range(n_side):
        for iy in range(n_side):
            for iz in range(n_side):
                if len(centers) >= n_water:
                    break
                c = np.array([(ix + 0.5) * spacing, (iy + 0.5) * spacing, (iz + 0.5) * spacing])
                c += rng.normal(0.0, 0.05 * spacing, size=3)
                centers.append(c % L)
            if len(centers) >= n_water:
                break
        if len(centers) >= n_water:
            break
    atoms = []
    for c in centers:
        # Random rotation
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        angle = rng.uniform(0, 2 * np.pi)
        K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
        R = np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * (K @ K)
        mol = (_MONOMER @ R.T) + c
        atoms.append(mol)
    coords = np.vstack(atoms) % L
    return coords, L


def write_gro(path: Path, coords: np.ndarray, L: float) -> None:
    """Write GROMACS .gro — coordinates and box in nm (input coords/L in Å)."""
    symbols = []
    for _ in range(N_WATER):
        symbols.extend(["OW", "HW1", "HW2"])
    coords_nm = coords * 0.1
    L_nm = L * 0.1
    lines = [f"SPC/E {N_WATER} waters educational box", f"{len(coords):5d}"]
    for i, ((x, y, z), name) in enumerate(zip(coords_nm, symbols), start=1):
        res = (i - 1) // 3 + 1
        lines.append(f"{res:5d}SOL  {name:>5s}{i:5d}{x:8.3f}{y:8.3f}{z:8.3f}")
    lines.append(f"{L_nm:10.5f}{L_nm:10.5f}{L_nm:10.5f}")
    path.write_text("\n".join(lines) + "\n")


def write_xyz(path: Path, coords: np.ndarray, L: float) -> None:
    symbols = []
    for _ in range(N_WATER):
        symbols.extend(["O", "H", "H"])
    lines = [str(len(coords)), f"32 H2O cubic box L={L:.6f} Angstrom"]
    for sym, (x, y, z) in zip(symbols, coords):
        lines.append(f"{sym:2s} {x:16.10f} {y:16.10f} {z:16.10f}")
    path.write_text("\n".join(lines) + "\n")
    path.with_suffix(".cell").write_text(f"{L:.10f} {L:.10f} {L:.10f}\n")


def main() -> None:
    out = Path(__file__).resolve().parent
    coords, L = pack_waters()
    write_gro(out / "water32_init.gro", coords, L)
    write_xyz(out / "water32_init.xyz", coords, L)
    print(f"Wrote {N_WATER} waters, L={L:.4f} Å → {out}")


if __name__ == "__main__":
    main()
