#!/usr/bin/env bash
# Use a fresh scratch directory for every full replay.
set -euo pipefail
cd "$(dirname "$0")"
w=$(mktemp -d /workdir/topanga-261220.XXXXXXXX)
echo "$w"
py=/workdir/wepppy/.venv/bin/python
rs=/workdir/wepp-forest-rs
native=/workdir/wepp-forest
export MPLCONFIGDIR="$w/mpl" PYTHONDONTWRITEBYTECODE=1
mkdir "$w/src" "$w/legacy"
git -C "$rs" archive 47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b | tar -x -C "$w/src"
pkg="$w/src/docs/work-packages/20261214_topanga_mutations"
git -C "$native" archive 3ac8e81ff53378a364ec7f3ea62eea3f53829688 src fpm-src | tar -x -C "$w/legacy"
git -C "$native" show 23918d27f:docs/release-notes/wepp_261010/render_mutation_figures.py > "$w/renderer.py"
for item in 7b6645ae1:261219 6850dcf2d:122 635ec968a:121; do
    git -C /workdir/wepppy show "${item%:*}:wepp_runner/bin/wepp_forest_rs_261219_hill" > "$w/${item#*:}"
    chmod +x "$w/${item#*:}"
done
(cd "$w" && sha256sum -c "$OLDPWD/inputs.sha256")
(cd "$w/src" && patch --fuzz=0 -p1 < "$pkg/rust-observer.patch" && cargo build --release --locked -j12)
bash "$pkg/build-forest.sh" "$w/legacy"
"$py" study.py "$w" run
"$py" study.py "$w" record
"$py" legacy.py "$w" legacy
"$py" extract_events.py "$w" current
"$py" extract_events.py "$w" legacy
bash build-sediment.sh "$w"
"$py" native_sediment.py "$w" collect > "$w/native.log" 2> "$w/native.sha256"
"$py" delivery.py "$w" extract
"$py" compare.py "$w" compare
"$py" precision.py "$w" precision
"$py" figures.py "$w" plots
"$py" effect_figure.py "$w" effects
"$py" magnitude.py "$w" magnitude
"$py" weights.py "$w" weights
"$py" weighted_figure.py "$w" plot
"$py" windows.py "$w" windows
"$py" verify.py "$w"
"$py" report.py
