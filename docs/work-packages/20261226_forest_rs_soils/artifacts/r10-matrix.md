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
