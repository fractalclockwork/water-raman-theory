"""Gas-phase H2O DFT: optimize, harmonic freqs, Raman activities via PySCF."""

from __future__ import annotations

from typing import Any

import numpy as np
from pyscf import dft, gto
from pyscf.geomopt.geometric_solver import optimize
from pyscf.hessian import thermo


# Approximate starting geometry (Å)
_WATER_XYZ = """
O  0.000000  0.000000  0.117300
H  0.000000  0.757200 -0.469200
H  0.000000 -0.757200 -0.469200
"""


def _build_mol(basis: str, charge: int = 0, spin: int = 0, coords_angstrom=None) -> gto.Mole:
    mol = gto.Mole()
    mol.atom = coords_angstrom if coords_angstrom is not None else _WATER_XYZ
    mol.basis = basis
    mol.charge = charge
    mol.spin = spin
    mol.unit = "Angstrom"
    mol.verbose = 0
    mol.build()
    return mol


def _make_mf(mol: gto.Mole, functional: str, conv_tol: float):
    mf = dft.RKS(mol)
    mf.xc = functional
    mf.conv_tol = conv_tol
    mf.verbose = 0
    return mf


def _polarizability_au(mf0, efield: float = 1.0e-3) -> np.ndarray:
    """Static dipole polarizability (a.u.) via finite-field dμ/dF."""
    mol = mf0.mol
    alpha = np.zeros((3, 3))
    rints = mol.intor("int1e_r", comp=3)
    h0 = mf0.get_hcore()

    for j in range(3):
        dips = []
        for sign in (+1.0, -1.0):
            mf = _make_mf(mol, mf0.xc, mf0.conv_tol)
            field = sign * efield

            def _hcore(*_args, h0=h0, rints=rints, j=j, field=field):
                return h0 - field * rints[j]

            mf.get_hcore = _hcore
            mf.kernel()
            if not mf.converged:
                raise RuntimeError("SCF failed in polarizability finite-field step")
            dips.append(np.asarray(mf.dip_moment(unit="AU"), dtype=float))
        alpha[:, j] = (dips[0] - dips[1]) / (2.0 * efield)
    return 0.5 * (alpha + alpha.T)


def _raman_activity(dalpha: np.ndarray) -> float:
    """Placzek Raman activity 45ā'² + 7γ'² from dα/dQ (a.u.)."""
    a_mean = np.trace(dalpha) / 3.0
    dxx, dyy, dzz = dalpha[0, 0], dalpha[1, 1], dalpha[2, 2]
    dxy, dyz, dzx = dalpha[0, 1], dalpha[1, 2], dalpha[2, 0]
    gamma2 = 0.5 * (
        (dxx - dyy) ** 2
        + (dyy - dzz) ** 2
        + (dzz - dxx) ** 2
        + 6.0 * (dxy**2 + dyz**2 + dzx**2)
    )
    return float(45.0 * a_mean**2 + 7.0 * gamma2)


def _mode_raman_activities(
    mol: gto.Mole,
    mf0,
    normal_modes: np.ndarray,
    step_bohr: float = 0.01,
) -> np.ndarray:
    """
    Finite-difference polarizability derivatives along normal modes.

    ``normal_modes`` columns are Cartesian displacements (3N), as returned by
    ``thermo.harmonic_analysis`` (already mass-weighted / normalized).
    """
    coords0 = mol.atom_coords()  # Bohr
    natm = mol.natm
    nmode = normal_modes.shape[1]
    activities = np.zeros(nmode)

    for k in range(nmode):
        mode = normal_modes[:, k].reshape(natm, 3)
        norm = np.linalg.norm(mode)
        if norm < 1e-8:
            continue
        mode = mode / norm
        alphas = []
        for sign in (+1.0, -1.0):
            coords = coords0 + sign * step_bohr * mode
            atom_str = [
                f"{mol.atom_symbol(i)} {coords[i, 0]} {coords[i, 1]} {coords[i, 2]}"
                for i in range(natm)
            ]
            mol_d = gto.Mole()
            mol_d.atom = "; ".join(atom_str)
            mol_d.basis = mol.basis
            mol_d.charge = mol.charge
            mol_d.spin = mol.spin
            mol_d.unit = "Bohr"
            mol_d.verbose = 0
            mol_d.build()
            mf = _make_mf(mol_d, mf0.xc, mf0.conv_tol)
            mf.kernel()
            if not mf.converged:
                raise RuntimeError(f"SCF failed for Raman displacement mode {k}")
            alphas.append(_polarizability_au(mf))
        dalpha = (alphas[0] - alphas[1]) / (2.0 * step_bohr)
        activities[k] = _raman_activity(dalpha)
    return activities


def run_water_raman_dft(cfg: dict[str, Any]) -> dict[str, Any]:
    """Optimize H2O, compute harmonic frequencies and Raman activities."""
    functional = cfg.get("functional", "B3LYP")
    basis = cfg.get("basis", "def2-SVP")
    charge = int(cfg.get("charge", 0))
    spin = int(cfg.get("spin", 0))
    conv_tol = float(cfg.get("conv_tol", 1e-8))
    maxsteps = int(cfg.get("opt_maxsteps", 100))

    mol0 = _build_mol(basis, charge=charge, spin=spin)
    mf0 = _make_mf(mol0, functional, conv_tol)
    mf0.kernel()
    if not mf0.converged:
        raise RuntimeError("Initial SCF did not converge")

    mol_eq = optimize(mf0, maxsteps=maxsteps)
    mf = _make_mf(mol_eq, functional, conv_tol)
    e_tot = mf.kernel()
    if not mf.converged:
        raise RuntimeError("Post-optimization SCF did not converge")

    hess = mf.Hessian().kernel()
    ha = thermo.harmonic_analysis(mol_eq, hess)
    freqs = np.asarray(ha["freq_wavenumber"], dtype=float)
    # PySCF may return complex for imaginary modes; take real part, negate if imag
    freqs_real = []
    for f in freqs:
        if np.iscomplexobj(f) or isinstance(f, complex):
            val = float(np.real(f))
            imag = float(np.imag(f))
            freqs_real.append(-abs(val) if abs(imag) > 1e-8 else val)
        else:
            freqs_real.append(float(f))
    freqs_arr = np.asarray(freqs_real, dtype=float)
    modes = np.asarray(ha["norm_mode"], dtype=float)
    # PySCF thermo: norm_mode shape is (nmode, natm, 3); columns of modes_mat are modes.
    if modes.ndim == 3:
        modes_mat = modes.reshape(modes.shape[0], -1).T
    else:
        modes_mat = modes
        if modes_mat.shape[0] != mol_eq.natm * 3:
            modes_mat = modes_mat.T

    activities = _mode_raman_activities(mol_eq, mf, modes_mat)

    atoms = [mol_eq.atom_symbol(i) for i in range(mol_eq.natm)]
    coords_ang = mol_eq.atom_coords(unit="Angstrom").tolist()

    vib_modes = []
    for i, (freq, act) in enumerate(zip(freqs_arr, activities)):
        vib_modes.append(
            {
                "index": i,
                "frequency_cm1": float(freq),
                "raman_activity": float(act),
            }
        )

    return {
        "functional": functional,
        "basis": basis,
        "energy_hartree": float(e_tot),
        "atoms": atoms,
        "coords_angstrom": coords_ang,
        "frequencies_cm1": freqs_arr.tolist(),
        "raman_activities": activities.tolist(),
        "modes": vib_modes,
        "n_imaginary": int(np.sum(freqs_arr < -1.0)),
        "n_real_modes": int(np.sum(freqs_arr > 50.0)),
    }
