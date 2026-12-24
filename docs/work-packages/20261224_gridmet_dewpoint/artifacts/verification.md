# Local verification

2026-12-24 UTC. WEPPpy base `5cadfcc7e043dbe95c93381aa0b4c00e4d65f077`.
Use the paired [A4b scaffold](https://github.com/rogerlew/cligen-rs/pull/9)
for the research protocol. These are synthetic fixtures, with no live
observation acquisition or calibration.

## Regression and reproducibility

Before the production change, all six producer cases failed. Receipt
`69c8bf8fb124480ea862f67310f9c5c8` showed a difference of 3.0767118 °C
on 365 of 366 days. The original interpolation test used a fixed
interpolator result. The final version runs the production interpolator.
The input temperatures are 3.729 and 12.89 °C, with RH 30.13–86.9%
except on leap day (85–99%). The project test independently exercises a
dry day in a two-year series with and without precipitation scaling.

The default developer image lacked Comrak. A first focused run also
identified an obsolete 10 °C floor expectation for 15 °C at 50% RH. MetPy
1.6.2 yields 4.665444498 °C. The corrected test still requires missing
suffixes and PRN sentinels. With the previously qualified
[worker base](../../20261223_cligen_rs_integration/artifacts/runtime-check.md)
and the [isolated test settings](../../20261223_cligen_rs_integration/artifacts/gates.md#archive-fixture-isolation),
634 passed and 19 skipped before adding the project-level dry-day assertion
and disposable RQ socket. Receipt `fa8729802a9f4c328de13f4d4ae42367`.

The final isolated run uses the same worker base with a directory at
`/workdir/weppcloud-wbt` for the standard mount and a private Unix socket
for RQ. No service or production image changed. Run from the candidate
using the configured test environment.

```bash
wctl run-pytest --profile python -- tests/nodb/test_cligen*.py tests/nodb/test_climate*.py tests/climate/test_cligen_*.py tests/climates/gridmet tests/climates/test_gridmet_propagation.py tests/nodb/test_base_unit.py tests/nodb/test_base_misc.py -q --tb=short -rs
```

| Executable | SHA-256 |
| --- | --- |
| Fortran cligen532 | `119ba1de5bc48757901224c8d6e91022a91bf255a45043a98579199e681aaddc` |
| Rust cligen-rs 6.0.0 | `6a23dbf0d25227974520c42a7022e02998d1858066215592b31db2e9f4d4e7d9` |

**638 passed, 15 skipped** in 106.64 s, receipt
`709b5d906a7d4f81be77fcad1fe769ed`. This includes both executables,
both producers, all four queued project cases, model input checks and
archive restoration. Fourteen optional Redis admission cases require a
separate TCP service and one historical parity project was absent. The
[correctness review](20261224_correctness_review.md) records the boundaries.
