# Disturbed publication check

29 December 2026 · [Rosetta integration](package.md) · [Previous review](../20261226_forest_rs_soils/artifacts/matrix.md)

The first broad run flagged the changed import path in wepp_soil_util.py.
This module now calls the Rust-backed Python wheel in V7778 migration,
Disturbed retention updates and 9002 serialization. Its requested inputs,
units and formatting are unchanged.

The native matrix ran with the legacy Python Rosetta package removed from
the import path. All 96 simulations and three severity summaries passed.
Among 486 distinct input files, 390 had the published SHA-256. The 96
generated soil files matched the prior review's retained inputs after
normalizing only the Build Date comments and checkout roots in Source
File comments. All 768 outputs matched the recorded SHA-256 values in
[publication provenance](../../../tests/disturbed/analysis_results_current.provenance.json).
Regeneration reproduced the [published report](../../../tests/disturbed/analysis_results_current.md)
byte for byte. The report and its provenance are unchanged.

~~~sh
wctl run-pytest --runtime-root "$RUNTIME" -- tests/disturbed/test_disturbed_matrix.py --run-disturbed-matrix -q
~~~

Use the receipt's temporary directory and its disturbed_matrix0 subdirectory.
In the same image, check the output digests and compare the regenerated report.

~~~sh
export ROOT
python - <<'PY'
import hashlib, json, os
from pathlib import Path
p = Path('tests/disturbed/analysis_results_current.provenance.json')
expected = {k: v for c in json.loads(p.read_text())['cases'] for k, v in c['outputs'].items()}
assert len(expected) == 768
for name, digest in expected.items():
    path = Path(os.environ['ROOT']) / 'output' / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
PY
python tests/disturbed/analyze_matrix.py --output-dir "$ROOT/output" \
  --context tests/disturbed/analysis_context.md --out "$ROOT/review.md"
cmp "$ROOT/review.md" tests/disturbed/analysis_results_current.md
~~~
