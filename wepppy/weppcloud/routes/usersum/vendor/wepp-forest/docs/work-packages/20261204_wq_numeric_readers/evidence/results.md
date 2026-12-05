# Numeric reader verification

The baseline is the released Linux beta 5 hillslope binary. Both candidate executables use the Forest build helper, GNU Fortran 13.3.0 and the pinned WEPP-WQ library. The source branch started at Forest default revision 900618dea8bc8446d2da0f3a5db316f0d3db62ee.

| Artifact | SHA-256 |
| --- | --- |
| Released beta 5 hillslope | 274594c6ad182abc4335a7ec4af1011cd4493c3a882a4be5a1585d19050420e2 |
| Candidate hillslope | c3038a2f316de79d4fba4ea00caa3fe816425ebfb457822b1d0b3546c1ded4a5 |
| Candidate watershed | ff0db1b98859fc3047f19773bcde0c70ae64b9fb6cf32594fc92d6bbd5d5ea04 |

## Results
All 75 scoped native tests passed, including 36 new reader cases.

The released executable returned zero and produced daily chemistry for all three corruptions. The candidate exited 1 on soil `cmn`, fertilizer `fminn` and pesticide `skoc`. Each diagnostic named its file, physical record 11, field and original input. Each failed before creating daily chemistry. The regression matrix also mutates every consumed real field independently.

Across 13 valid decks all 117 generated files matched, including daily chemistry and binary hillslope passes. The positive fertilizer control selects row 1 and applies 10 kg/ha. Changing its mineral N fraction from 0 to 0.4 changes the daily file in both builds. Quoted names, comma delimiters, a D exponent and repeat notation give identical valid results. [Artifact hashes and failure details](comparison.json)

Both host binaries completed the three-year host smoke. The chemistry smoke checked 3,285 finite dated layer records and N, P and pesticide responses. A supplementary ten-year p33 replay matched all nine stored WP7 file hashes. It used a private copy of the incident deck outside the test suite.

## Review findings and dispositions

- GNU numeric conversion can raise SIGFPE on `1e9999` while production overflow trapping is enabled. The input conversion temporarily masks overflow, restores the caller's floating-point status, then rejects the nonfinite result. Native soil and fertilizer probes cover this case.
- A short database row could consume values from the next entry. The reader parses one physical record into temporary storage. A two-row regression checks the first missing field and its record.
- A pesticide ID was previously used as an array index inside the read. The loader now checks the ID against the allocated compound count and the legacy name table before assigning any array element. Fertilizer retains its historical row-order lookup.
- Fortitude passed for the new module. The name output argument uses the caller's existing character length because fertilizer and pesticide names have different widths.

## Reproduction

Run in the Forest checkout with a WEPP-WQ checkout, a released beta 5 hillslope, and a Python environment with pytest. Set WQ_SRC, BASELINE and OUT to their paths.

```bash
tools/build_wepp_wq_pair.sh "$WQ_SRC" "$OUT"
export WEPP_HBP_VALIDATION_BINARY="$OUT/wepp"
export WEPP_WQ_VALIDATION_BINARY="$OUT/wepp_hill"
PATH=/usr/bin:/bin:$PATH python -m pytest -q tests/test_wepp_wq*.py tests/test_hbp_routed_areas.py
python docs/work-packages/20261204_wq_numeric_readers/evidence/compare.py "$BASELINE" "$OUT/wepp_hill"
python tools/smoke_wepp_wq_release.py "$OUT/wepp_hill"
tools/smoke_wepp_binary_host.sh "$OUT/wepp"
tools/smoke_wepp_binary_host.sh "$OUT/wepp_hill"
fortitude check src/wepp_wq/forest_numeric_input.f90
```
