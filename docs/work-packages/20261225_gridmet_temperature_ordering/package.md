# gridMET daily temperature ordering

Opened 2026-12-26 UTC. Owner is the WEPPpy operator. Codex implements and verifies.

Point gridMET data can contain Tmax below Tmin. Independent cubic interpolation
can also cross ordered extrema. Jimf can publish inverted WEPP inputs and
subsequent PRISM revision can reject them. Mapped CLIGEN-RS can reject even
crossings hidden by PRN rounding with "reversed temperature extrema".

Apply [ADR-0193](../../adrs/ADR-0193-gridmet-temperature-ordering.md) at
each gridMET forcing boundary. Preserve source files, dew point policy,
missing data handling, generator selection and native interpolation.
No archive rewrite, executable release or deployment.

Acceptance requires real PRN and mapped generation, ordered daily readback,
a downstream WEPP input check, independent review, regression gates and
integration through a PR. Security impact is none. No trust boundary, access
or process changes require a dedicated security review.

See the [tracker](tracker.md) and [contract decision](artifacts/20261226_contract_decision.md).
