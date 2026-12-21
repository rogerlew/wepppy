#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/screens
python3 draw.py
for run in 1 2; do
  lualatex -no-shell-escape -halt-on-error -interaction=nonstopmode -jobname=wepp-forest-rs -output-directory=build main.tex > "build/compile-$run.txt" || { tail -30 "build/compile-$run.txt"; exit 1; }
done
pdf=build/wepp-forest-rs.pdf
pdfinfo "$pdf" | grep -E 'Pages:|Page size:|File size:'
pdftotext -layout "$pdf" build/text.txt
pdftoppm -scale-to 1920 -png "$pdf" build/screens/slide
magick montage build/screens/slide-??.png -tile 4x5 -geometry 480x270+5+5 -background '#c4ceca' build/overview.png
python3 check.py
cp "$pdf" wepp-forest-rs.pdf
