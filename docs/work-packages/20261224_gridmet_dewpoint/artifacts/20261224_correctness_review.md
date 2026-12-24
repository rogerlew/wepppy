# gridMET dew point correctness review

Codex reviewed `fix/gridmet-unclipped-dewpoint` against
[Observed routing and outputs](../../../schemas/cligen-executable-selection-contract.md#observed-routing-and-outputs)
and [ADR-0192](../../../adrs/ADR-0192-gridmet-dewpoint.md) on 2026-12-24 UTC.

## Outcome and failure class

Both point retrieval and spatial interpolation applied a legacy model edit
before recording the source table. The mapped engine faithfully propagated
the edited scalar. A comparison between input and v2 alone therefore passed.
The revised test computes the reference from temperature and RH **before**
the producer runs. On the base, all six cases failed at Parquet readback.
The dry days stored 3.729 °C instead of about 0.652288 °C. February 29 was
deliberately humid and did not require a floor.

## Valid states and errors

| State | Behavior and check |
| --- | --- |
| No prior climate | Fresh project creation and climate build in `test_project_to_model`. |
| Empty or incomplete mapped year | The mapped route still requires ordered complete years. No PRN fallback. |
| Populated | Both clients retain RH and TD. The interpolator uses a uniform 5 × 5 grid and the service interpolation methods. |
| Partly published PRN year | Preserve missing suffix, PRN sentinels and generated text suffix. Reject internal holes. |
| Earlier acquisition | Existing files stay readable. Applying the same floor twice is idempotent. Regenerate from source for unfloored data. |
| Invalid or untrusted input | No admission, executable selection, path or schema check changes. Existing release and date failures still reject the build. |

A missing source column is a producer error. Real acquisition derives TD
from both temperature extrema, so its table already includes Tmin. The
old suffix test omitted this field. The fixture now includes it. Generation
failure can leave acquisition and attempt evidence. Use the existing build
status and retry mechanism. A failed attempt cannot stand in for v2 output.

## Generated artifact evidence

The [producer tests](../../../../tests/nodb/test_cligen_observed_producers.py)
supply fixed network responses and grid cells for 2020. They exercise
the real point and spatial calculations, Parquet writers and executables.

| Boundary | Acceptance |
| --- | --- |
| Acquisition | Read point and spatial Parquet. Compare all 366 days to MetPy from the input pairs, with 1e-12 °C tolerance for K conversion. Check exact RH values. |
| Mapped forcing | Read the Parquet named in the generated YAML. Check exact temperatures, RH and TD against acquisition. |
| Mapped generation | Check all v2 TD and RH values, retained precipitation precision and text identity with raw Rust output. |
| Legacy replacement | Run Rust PRN and Fortran PRN. Compare TD against max(TD, original Tmin) within one-decimal text precision. Check radiation and wind. |
| Project consumption | [Project tests](../../../../tests/nodb/test_cligen_project.py) reload selection, inspect typed and active weather, verify prepared hillslope and channel climate bytes and run WEPP. |

SNOTEL supplementation and DEP NEXRAD daily overrides now pass the same
legacy-bounded vector at their existing replacement calls. Their date
handling is unchanged. These call sites were inspected separately. No
end-to-end claim for these two secondary workflows.

## Observability and limits

The existing CLIGEN build directory, acquisition files, source mappings,
attempts, active climate, reports and provenance retain their names and
visibility. No new storage or cleanup rule. Existing project archive and
restore tests cover both policies. No live UI, download, station service
or deployment check. The evidence covers controlled project builds only.

## Findings and verdict

The acquisition floor and the obsolete suffix expectation are resolved.
The [domain verification](verification.md) supports local acceptance.
No open high or medium findings in the changed paths. An old acquisition
cannot prove an unclipped scalar. Use fresh inputs for A4b. Deployment
and any project rebuild remain separate operator actions.
