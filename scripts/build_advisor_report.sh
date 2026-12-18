#!/usr/bin/env bash
# Build docs/advisor-report.pdf for US Letter without clipped figures.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
pandoc docs/advisor-report.md -o docs/advisor-report.pdf \
  --from markdown \
  --pdf-engine=xelatex \
  -V geometry:margin=1in \
  -V mainfont="Noto Serif" \
  -V documentclass=article \
  -H docs/advisor-report/pandoc-header.tex \
  --lua-filter=docs/advisor-report/gfm.lua \
  --resource-path=.:docs:docs/advisor-report/figures:data/figures
echo "Wrote docs/advisor-report.pdf"
