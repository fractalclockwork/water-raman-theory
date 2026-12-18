#!/usr/bin/env python3
"""Concatenate CP2K per-step IONS+CENTERS XYZ dumps into one multi-frame XYZ.

CP2K with WANNIER_CENTERS / EACH MD 1 often writes:
  PROJECT-HOMO_centers_s1-1_<step>.xyz
instead of one multi-frame file. TRAVIS wants a single XYZ stream.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--glob",
        default="water32_prod-HOMO_centers_s1-1_*.xyz",
        help="Glob relative to --dir (numeric suffix sorted)",
    )
    p.add_argument("--dir", type=Path, default=Path("aimd/cp2k"))
    p.add_argument(
        "--out",
        type=Path,
        default=Path("aimd/travis/water32_prod-wannier.xyz"),
    )
    p.add_argument("--stride", type=int, default=1, help="Keep every Nth frame")
    p.add_argument("--max-frames", type=int, default=0, help="0 = all")
    args = p.parse_args()

    files = sorted(
        args.dir.glob(args.glob),
        key=lambda f: int(f.stem.rsplit("_", 1)[-1]),
    )
    if not files:
        raise SystemExit(f"No files matching {args.dir / args.glob}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with args.out.open("w") as out:
        for i, f in enumerate(files):
            if i % args.stride != 0:
                continue
            text = f.read_text()
            if not text.endswith("\n"):
                text += "\n"
            out.write(text)
            kept += 1
            if args.max_frames and kept >= args.max_frames:
                break
    print(f"Wrote {kept} frames → {args.out} (from {len(files)} source files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
