# Agriculture report tracker

## Status

2026-12-04 01:40 UTC. Implemented locally in `24a6298b1` after WIP checkpoint `a753c1e12`. Verified actual Forest results and independent editor persistence. Full repository pytest in progress.

## Implementation board

- [x] Verify target-local artifacts, coverage and formulas. Verify the parameterization ADR against the executed examples.
- [x] Implement parent price persistence and Unitizer conversion.
- [x] Build the comparison, report entry, browser interaction and print view.
- [ ] Reconcile Forest results, run regression gates and close correctness and security reviews.

## Decisions

Use the parent WEPP-WQ NoDb as the authority for nitrogen price across scenarios. A saved zero is a meaningful project assumption. See the [report specification](../../schemas/agriculture-scenario-report.md#price-units-and-persistence).

## Review disposition

The [review record](artifacts/20261204_scaffold_review.md) resolves all scaffold findings. The [contract checkpoint](artifacts/20261204_contract_decision.md) and [parameterization ADR](../../adrs/ADR-0164-agriculture-report-fertilizer-cost.md) precede implementation. See the [correctness review](artifacts/20261204_correctness_review.md) and [security disposition](artifacts/20261204_security_review.md).

Standalone pre-implementation contract and review checkpoint: `df8f0a78be49ede9443b249f0cbb38964ec1c988`.
