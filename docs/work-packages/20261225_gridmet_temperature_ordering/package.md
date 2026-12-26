# gridMET daily temperature ordering

Closed 2026-12-26 UTC. The WEPPpy operator sponsored the fix. Codex implemented and verified it.

Point gridMET data can contain Tmax below Tmin. Independent cubic interpolation
can also cross ordered extrema. Jimf can publish inverted WEPP inputs and
subsequent PRISM revision can reject them. Mapped CLIGEN-RS can reject even
crossings hidden by PRN rounding with "reversed temperature extrema".

Applied [ADR-0193](../../adrs/ADR-0193-gridmet-temperature-ordering.md) at
each gridMET forcing boundary. Preserved source files, dew point policy,
missing data handling, generator selection and native interpolation.
No archive rewrite, executable release or deployment.

[PR 894](https://github.com/rogerlew/wepppy/pull/894) merged at
59190f22e. The [review and replay](artifacts/20261226_correctness_review.md)
confirmed ordered PRN and mapped generation, downstream PRISM revision
and a complete WEPP simulation on hillslope 2785. No security boundary
changed. Security impact was none and no separate security review was needed.

Existing projects retain their results until rebuilt. Deployment and
archive regeneration remain outside this package.

See the [tracker](tracker.md) and [contract decision](artifacts/20261226_contract_decision.md).
