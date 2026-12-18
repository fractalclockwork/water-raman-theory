"""Load spectrometer-lab published water-Raman series."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from water_raman_theory.convert.stokes import em_nm_to_stokes_cm1


def lab_series_dir(lab_root: Path, series_id: str) -> Path:
    return Path(lab_root) / series_id


def load_lab_csv(path: Path | str) -> dict[str, np.ndarray]:
    """Load blank-corrected water-raman CSV (wavelength_nm, sample_on, blank, corrected)."""
    path = Path(path)
    data = np.genfromtxt(path, delimiter=",", names=True, dtype=None, encoding="utf-8")
    return {
        "wavelength_nm": np.asarray(data["wavelength_nm"], dtype=float),
        "sample_on": np.asarray(data["sample_on"], dtype=float),
        "blank": np.asarray(data["blank"], dtype=float),
        "corrected": np.asarray(data["corrected"], dtype=float),
    }


def load_lab_run_json(path: Path | str) -> dict[str, Any]:
    with Path(path).open() as f:
        return json.load(f)


def load_lab_summary(series_dir: Path | str) -> dict[str, Any]:
    series_dir = Path(series_dir)
    summary = series_dir / f"{series_dir.name}-summary.json"
    if not summary.exists():
        # fallback: any *-summary.json
        matches = list(series_dir.glob("*-summary.json"))
        if not matches:
            raise FileNotFoundError(f"No summary JSON in {series_dir}")
        summary = matches[0]
    with summary.open() as f:
        return json.load(f)


def extract_peak_nm(meta: dict[str, Any]) -> float | None:
    """Peak wavelength from run JSON (review_analysis / peaks / peak)."""
    review = meta.get("review_analysis") or {}
    peak = review.get("peak") or meta.get("peak")
    if isinstance(peak, dict) and peak.get("observed_nm") is not None:
        return float(peak["observed_nm"])
    peaks = meta.get("peaks") or []
    if peaks and isinstance(peaks[0], dict) and peaks[0].get("observed_nm") is not None:
        return float(peaks[0]["observed_nm"])
    return None


def peak_to_stokes(peak_nm: float, excitation_nm: float) -> float:
    return float(em_nm_to_stokes_cm1(peak_nm, excitation_nm))


def continuum_residual(
    wavelength_nm: np.ndarray,
    corrected: np.ndarray,
    left: tuple[float, float] = (380.0, 386.0),
    right: tuple[float, float] = (410.0, 420.0),
) -> np.ndarray:
    """Linear continuum residual (wing baseline), matching lab assessment practice."""
    wl = np.asarray(wavelength_nm, dtype=float)
    y = np.asarray(corrected, dtype=float)
    mask = ((wl >= left[0]) & (wl <= left[1])) | ((wl >= right[0]) & (wl <= right[1]))
    if np.count_nonzero(mask) < 2:
        return y - np.mean(y)
    coeffs = np.polyfit(wl[mask], y[mask], 1)
    baseline = np.polyval(coeffs, wl)
    return y - baseline


def load_technical_mean_spectrum(
    series_dir: Path | str,
    replicate_kinds: tuple[str, ...] = ("technical",),
) -> dict[str, Any]:
    """Average corrected spectra for selected replicate kinds; collect peaks."""
    series_dir = Path(series_dir)
    peaks: list[float] = []
    spectra: list[np.ndarray] = []
    wavelengths: np.ndarray | None = None
    excitation_nm: float | None = None

    for json_path in sorted(series_dir.glob("water-raman-*.json")):
        meta = load_lab_run_json(json_path)
        kind = meta.get("replicate_kind")
        if kind not in replicate_kinds:
            continue
        peak = extract_peak_nm(meta)
        if peak is not None:
            peaks.append(peak)
        settings = meta.get("ls55_optics") or meta.get("settings") or {}
        if excitation_nm is None and settings.get("ex_nm") is not None:
            excitation_nm = float(settings["ex_nm"])
        csv_name = json_path.with_suffix(".csv").name
        csv_path = series_dir / csv_name
        if not csv_path.exists():
            art = (meta.get("artifacts") or {}).get("csv")
            if art:
                # published artifact path may be relative to spectrometer-lab root
                candidate = series_dir / Path(art).name
                if candidate.exists():
                    csv_path = candidate
        if not csv_path.exists():
            continue
        spec = load_lab_csv(csv_path)
        if wavelengths is None:
            wavelengths = spec["wavelength_nm"]
        spectra.append(spec["corrected"])

    if wavelengths is None or not spectra:
        raise FileNotFoundError(f"No matching lab spectra in {series_dir}")

    mean_corrected = np.mean(np.vstack(spectra), axis=0)
    residual = continuum_residual(wavelengths, mean_corrected)
    peak_mean = float(np.mean(peaks)) if peaks else float(wavelengths[np.argmax(residual)])
    return {
        "wavelength_nm": wavelengths,
        "corrected_mean": mean_corrected,
        "residual": residual,
        "peak_nm_mean": peak_mean,
        "peak_nm_list": peaks,
        "n_runs": len(spectra),
        "excitation_nm": excitation_nm or 350.0,
    }
