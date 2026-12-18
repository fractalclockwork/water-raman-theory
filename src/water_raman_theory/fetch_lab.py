"""Download published spectrometer-lab series from GitHub raw URLs."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{path}"


def _get_json(url: str) -> list | dict:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "water-raman-theory"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "water-raman-theory"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def _walk_and_fetch(repo: str, ref: str, rel_path: str, dest_root: Path, remote_root: str) -> int:
    """Recursively fetch files under a GitHub contents path into dest_root."""
    url = API.format(repo=repo, path=rel_path, ref=ref)
    try:
        listing = _get_json(url)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"GitHub API error for {rel_path}: {e}") from e
    if not isinstance(listing, list):
        raise RuntimeError(f"Expected directory listing for {rel_path}")

    count = 0
    for item in listing:
        name = item["name"]
        item_path = item["path"]
        if item["type"] == "dir":
            count += _walk_and_fetch(repo, ref, item_path, dest_root, remote_root)
            continue
        # Map remote .../water-raman/<series>/... → dest_root/...
        rel = item_path
        prefix = remote_root.rstrip("/") + "/"
        if rel.startswith(prefix):
            rel = rel[len(prefix) :]
        dest = dest_root / rel
        raw = item.get("download_url") or RAW.format(repo=repo, ref=ref, path=item_path)
        _download(raw, dest)
        count += 1
    return count


def fetch_series(
    *,
    repo: str,
    ref: str,
    experiment: str,
    series_id: str,
    dest: Path,
) -> int:
    """Fetch `data/published/<experiment>/<series_id>/` into ``dest``."""
    remote_root = f"data/published/{experiment}/{series_id}"
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    return _walk_and_fetch(repo, ref, remote_root, dest, remote_root)
