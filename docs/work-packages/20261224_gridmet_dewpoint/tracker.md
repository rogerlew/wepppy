# gridMET dew point tracker

## Status

2026-12-24 UTC. **Scaffolded.** The operator requested two separate work
packages. [A4b-STOCH](https://github.com/rogerlew/cligen-rs/pull/9) covers
calibration. This package covers WEPPpy acquisition, the Jimf option and
verification. The [decision](artifacts/20261224_contract_decision.md)
and [ADR](../../adrs/ADR-0192-gridmet-dewpoint.md) are prepared.

## Decisions

- 14:55 UTC. Preserve unclipped gridMET acquisition and mapped forcing.
  Reserve the adjustment for text postprocessing. PRN carries no dew point.
- 15:06 UTC. Require a Jimf checkbox under Climate advanced options, on by
  default, with seasonal ET guidance. Keep this change documentation-only.
- 15:07 UTC. Run the broader WEPPpy suite during package execution. The
  superseded implementation proposal was closed without merging. Its
  interrupted broad run and earlier focused checks cannot qualify this design.

## Remaining work

1. Obtain two independent read-only reviews of the contract, record the
   disposition and checkpoint revision, then begin the implementation branch.
2. Verify both clients, wire the preference through single and multiple
   builds, and exercise the saved state and generated artifacts.
3. Run the focused and broader gates, record receipts and resolve findings.
   Finish the correctness review and handoff before closing the package.
