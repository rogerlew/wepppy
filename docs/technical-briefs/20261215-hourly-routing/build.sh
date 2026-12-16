#!/bin/sh
set -eu
export SOURCE_DATE_EPOCH=1797336000 FORCE_SOURCE_DATE=1
mkdir -p build
for pass in 1 2
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build main.tex >build/compile.log || { tail -40 build/compile.log; exit 1; }
done
pdftotext -layout build/main.pdf build/main.txt
grep -E 'Overfull|Underfull|Warning' build/main.log || :
python3 - <<'PY'
for i, p in enumerate(open("build/main.txt").read().strip().split("\f"), 1):
    lines=[line.strip() for line in p.splitlines() if line.strip()][1:-1]
    print(i, len(p.splitlines()), lines[0][:40], lines[-1][-60:])
PY
