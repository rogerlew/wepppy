# Final integrated Palouse regression gate

The full WEPPpy suite ran after the Forest watershed and treatment audit on `598241899ae549cac38911fabd89922477d50827`, with revision 4 of both WEPP executables and the merged feature-access implementation. **15,250 passed, 545 skipped, and 15 failed.** All 15 failures reproduced on the integrated branch’s merge base, `00d194584fa669149a6096e49c86f6f4e3637c4d`. The broad run found no release-owned regression.

## Coverage

WCTL collected 15,810 selected tests in 880 modules and deselected 99 opt-in Disturbed matrix tests. Four disjoint module groups covered every selected test ID. All four receipts verified the frozen commit with empty source-change and runtime-change lists. The workers ran in separate networks with private Redis, PostgreSQL databases, scratch and lifecycle-lock directories. The Compose project used a blocked host Docker socket.

| Worker | Selected | Passed | Skipped | Failed | WCTL receipt |
| --- | ---: | ---: | ---: | ---: | --- |
| 0 | 3,959 | 3,809 | 146 | 4 | `6cb9ba84806746cc84d0691509a3386b` |
| 1 | 3,886 | 3,736 | 143 | 7 | `17ce1e125cea41da8210dd66d10c7a63` |
| 2 | 4,014 | 3,875 | 135 | 4 | `d3fb4f600e664d749a1d130dd262354c` |
| 3 | 3,951 | 3,830 | 121 | 0 | `2f9b871fa2f1478b8503cccf83177248` |

## Failure dispositions

| Tests | Observed behavior |
| ---: | --- |
| 7 | GL dashboard route tests construct a Ron fixture without the `reference_overlays` attribute. |
| 4 | Palouse interface rendering in a synthetic Flask app fails because the fixture omits the `public_utilities` template global. |
| 2 | Rejected archive restores create a query publication lock file that the assertions expect to be absent. |
| 1 | Deleting an already-missing batch workspace creates two catalog lock files. The test expects one. |
| 1 | The Omni malformed-request matrix encounters a prior test’s temporary project directory in Redis for synthetic run `run-123`. The agriculture-report parent-path check returns 404 before the request reaches payload parsing. |

The first 14 failures reproduced on the merge base (receipt `6b0219a1ac3e40118013d10faaa8127d`). Replaying the Omni case on the merge base with the affected worker’s cached directory reproduced the exception (`fb0b956888f6453f80a2f35ed7fdd3a6`). The integrated candidate passed with the canonical cached directory (`1c3d0fa59ad4473a87a498c2c08622a5`). The zero-reference climate test that had failed on an earlier advisory CI job passed in this full run. The GeoJSON query also passed with the test image’s packaged DuckDB spatial extension restored in scratch.

## Reproduction

On Forest, `/workdir/palouse-suite-TGld5y/post-audit 598241899ae549cac38911fabd89922477d50827` runs the collection and four WCTL workers. The single-worker equivalent in a fully provisioned runtime is `wctl run-pytest -- tests -q --tb=short`. The retained directory is `/workdir/palouse-suite-TGld5y/audit-598241899ae5-bn3zIV`. Collection receipt `82245202cdf24b7c83db24df04378c7e` and the per-worker receipts contain the exact selected paths and preflight checks. The ordered node-ID list SHA-256 is `0cc8f5103f927f5cc78a324f07a0e5ccbe290c9001218c45cf958482065bd3be`.

Both executable files matched their committed sidecars. The watershed SHA-256 was `0ddc851517c0a2f1ba8e8f39c7e344599c46a9ffabee1947e99eb7236e9f62d7` and the hillslope SHA-256 was `3a2f358bbc0e2cea794f7e2286824f7848940467fbd7ebb0f2cd8e294af3e0f1`. The paired WEPPpyo3 release was `4ca542e3456718f3a6303b96549ab2fbb42860da`.
