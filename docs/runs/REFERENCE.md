# Frozen water AIMD envelope

| Field | Value |
|-------|-------|
| **Status** | **Frozen** |
| Run id | `20261118T035557Z` |
| Science collect | stride **8** / 4 fs (Nyquist ~4169 cm⁻¹) |
| AIMD O–H max | **396.05 nm** (\|Δ\| vs lab **0.85 nm**) |
| Do not cite | `aimd/travis/archive_s20_*` (undersampled) |

## Canonical artifacts

| Path | Role |
|------|------|
| [`20261118T035557Z_water32_aimd.md`](20261118T035557Z_water32_aimd.md) | Run report |
| [`data/runs/20261118T035557Z/envelope_reference.json`](../../data/runs/20261118T035557Z/envelope_reference.json) | Locked metrics |
| [`data/theory/comparison_liquid.json`](../../data/theory/comparison_liquid.json) | Live three-way compare (`envelope_status: frozen`) |
| [`data/figures/water_raman_monomer_aimd_lab.png`](../../data/figures/water_raman_monomer_aimd_lab.png) | Overlay figure |
| `aimd/travis/spectrum_raman.csv` | Science TRAVIS CSV |

`data/runs/LATEST` → `20261118T035557Z`.

## Verify

```bash
uv run python scripts/aimd_travis_smoke.py --verify-envelope
uv run pytest -q tests/test_water_envelope_freeze.py tests/test_nyquist_preflight.py
```
