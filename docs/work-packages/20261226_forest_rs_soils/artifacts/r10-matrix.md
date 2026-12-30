# R10 · Disturbed publication review

30 December 2026 · [Project guide](r10.md) · [Previous review](../../20261229_rosetta_ptf/disturbed.md) · [Source record](../../../../tests/disturbed/analysis_source_reviews_current.json)

The broad check at 8e98321b9 identified managements.py in the published
source inventory. The sole change adds an exact, case-insensitive match
for disturbed-oss-v1 in load_map. Its 70 entries are byte-identical to
the current disturbed-rs and disturbed maps. No earlier selection uses
the new name. Keep the publication and provenance unchanged.

Using the R10 runtime and the [previous review procedure](../../20261229_rosetta_ptf/disturbed.md),
the 96 century runs with wepp_261010 and three severity summaries passed
in 325.16 seconds. Receipt 68c53fb529724980b787baaff98c1ae3 passed source
and runtime validation. The three warnings included a NumPy binary size
warning at import. The comparison below covers this image only.

Of 486 distinct inputs, 390 matched the publication SHA-256 values.
For the 96 soil files, remove only the lines starting with
`#   Build Date:` and compare with the previous review directory.
All other bytes, including the source paths, matched. Each of the
768 output SHA-256 values matched publication. Regenerate the analysis
inside the same runtime with the native interchange extension. The
[report](../../../../tests/disturbed/analysis_results_current.md) matched byte
for byte, SHA-256 31cbd80b8996db905a9bdb4b20666132af8a124c93abbbeebb75a98ba770b947.

## Roads source review

The second broad run stopped at the matching Roads source guard.
Roads uses the traffic-specific management templates. It never selects
the new mapping name. At 6069f7395, the [complete matrix and analyzer](../../../../tests/roads/README.md)
reproduced all 516 profile summaries and management readbacks. The isolated
test receipt 87af56fefefc45218dfca26c7e6fb514 passed in 362.99 seconds
with two warnings. The offline analysis had no cache or notification
service. It verified all 3,612 native output and 1,032 template digests.
Of 2,580 prepared inputs, only 372 soil digests differed from publication.
All 516 soils matched the [retained review](matrix.md#roads-publication-review-27-december-2026-utc).
The replay is under /workdir/scratch/r10.72736/broad/tmp/wt-pfb8pco4/roads_matrix0.
Preserve the [full-project routing warning](../../../../tests/roads/analysis_staleness_current.json).
The profile comparison cannot resolve that question.
