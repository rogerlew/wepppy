# Agriculture report tracker

## Status

2026-12-04 01:17 UTC. Scaffold and specification reviewed by three independent agents. Implementation and runtime verification pending.

## Implementation board

- [ ] Verify target-local artifacts, coverage and formulas. Verify the parameterization ADR against the executed examples.
- [ ] Implement parent price persistence and Unitizer conversion.
- [ ] Build the comparison, report entry, browser interaction and print view.
- [ ] Reconcile Forest results, run regression gates and close correctness and security reviews.

## Decisions

Use the parent WEPP-WQ NoDb as the authority for nitrogen price across scenarios. A saved zero is a meaningful project assumption. See the [report specification](../../schemas/agriculture-scenario-report.md#price-units-and-persistence).

## Review disposition

The [review record](artifacts/20261204_scaffold_review.md) resolves all scaffold findings. The [contract checkpoint](artifacts/20261204_contract_decision.md) and [parameterization ADR](../../adrs/ADR-0164-agriculture-report-fertilizer-cost.md) precede implementation. Runtime correctness and security reviews remain open.

Standalone pre-implementation contract and review checkpoint: `df8f0a78be49ede9443b249f0cbb38964ec1c988`.
