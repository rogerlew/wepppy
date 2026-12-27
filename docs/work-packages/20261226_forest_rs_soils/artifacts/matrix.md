# Legacy Disturbed matrix review

26 December 2026 · [Tracker](../tracker.md) · [Original publication](../../../../tests/disturbed/analysis_results_current.md) · [Source review history](../../../../tests/disturbed/analysis_source_reviews_current.json)

The new branch in managements.py selects a separate map only for the exact case-insensitive name disturbed-rs. The canonical Disturbed matrix continues through the previous path. This check concerns compatibility. The [native checks](evidence.md) exercise the new path.

## Results

All 96 synthetic 100-year cases completed using wepp_261010_hill, SHA-256 d8ea3a07a29ef1e754c5362bd7931cc3a93486d75faa32df5c5f2e821c22d698. The publication check correctly identified the changed management source before review. Of 486 distinct inputs, 390 matched the published hashes. All 96 generated soils matched the retained Armored KS run after normalizing only the timestamp in the Build Date comment and the checkout root in the Source File comment. Every data row and management file matched.

The Ubuntu host runtime (glibc 2.39) differed from the publication in 556 of 768 outputs. For example, case 1 water output on day 364 of 2000 had 11.49748 mm runoff versus 11.49757 mm in the reference. Replaying the same inputs and binary using the weppcloud runtime (Debian glibc 2.41) restored **768 of 768** published file hashes. Regenerating the report produced the published SHA-256 31cbd80b8996db905a9bdb4b20666132af8a124c93abbbeebb75a98ba770b947. This comparison isolates the runtime library set. It does not identify which library causes the difference.

## Reproduction

Use the [private test environment](evidence.md). Generate inputs in a fresh temporary directory with the matrix command in the tracker. Run the binary in the reference environment from the generated runs directory with each p1.run through p96.run on standard input. Preserve the original host outputs separately. The local replay used the container's loader with its own library directory containing libc, libm, libmvec, libgcc_s, libgfortran and libquadmath. The retained directory below contains runs, output, the runtime and per-case logs.

```bash
root=/workdir/scratch/soil-matrix.sjuJZv/matched
python - "$root" <<'PY'
from pathlib import Path
import hashlib, json, sys
root = Path(sys.argv[1])
record = json.loads(Path('tests/disturbed/analysis_results_current.provenance.json').read_text())
outputs = {k: v for c in record['cases'] for k, v in c['outputs'].items()}
assert len(outputs) == 768
for name, sha in outputs.items():
    assert hashlib.sha256((root / 'output' / name).read_bytes()).hexdigest() == sha, name
PY
python tests/disturbed/analyze_matrix.py --output-dir "$root/output" --context tests/disturbed/analysis_context.md --out "$root/review.md"
cmp "$root/review.md" tests/disturbed/analysis_results_current.md
```

The post-review publication, matrix contract and route checks passed all 16 tests. The original report and provenance remain unchanged. The source review records the new hash alongside the previous reviewed changes.

## Roads publication review, 27 December 2026 UTC

The [second CI baseline](https://github.com/rogerlew/wepppy/actions/runs/52038105966) flagged the same managements.py change in the [Roads source inventory](../../../../tests/roads/analysis_staleness_current.json). The only new branch selects the exact disturbed-rs name. Roads selects the legacy management template by traffic in tests/roads/roads_matrix.py. It never requests that map. The existing warning about stale full-project routing remains in force.

At WEPPpy 18dddb8c6 with wepppyo3 8e83eea, run the [516-profile matrix and analyzer](../../../../tests/roads/README.md) with the original wepp_260409_hill binary. The retained host run is in /workdir/scratch/forest-soils-roads.O9EHWa/run/roads_matrix0. For the matched run in the sibling matched directory, keep each prepared input and the shared files, run the same hill binary with the reference loader and libraries described above and recompute output hashes from the new files before analysis. Compare the case names, generated management readbacks and summaries with matrix_results_current.json and the hashes with analysis_provenance_current.json.

All 516 cases passed. The 516 management files, their readbacks and all 1,032 template hashes matched. Of 2,580 inputs, only 372 soil hashes differed, the same count reported by the previous review. The host produced 1,374 differing output files. With the reference runtime all 3,612 outputs matched byte for byte. The original report, inputs recorded in its provenance and stale notice are unchanged.
