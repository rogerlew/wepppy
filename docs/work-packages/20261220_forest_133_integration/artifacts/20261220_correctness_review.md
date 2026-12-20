# Correctness and user experience review

The independent correctness reviewer approved the contract at 19:01:55 UTC on December 20, 2026 and the final implementation at 19:22:21 UTC. Reviewed changes from `93f82140b` through the working tree committed as `a03f8c94e`. No open findings. See the [contract decision](20261220_contract_decision.md) and [validation](20261220_validation.md).

## Findings and resolution

The 19:16 UTC review found that a retired Rust name could reach positional preparation or cleanup through direct runs. Weighted AgFields could accept a retired parent. The 19:20 follow-up also identified a missing companion risk before cleanup. A saved choice must remain visible for correction. It must never authorize deleting an earlier result.

The preparation check now rejects retired names and checks the installed pair before project, batch and culvert cleanup and both preparation stages. Direct execution rejects retired names before positional dispatch. Omni checks the baseline before reuse or reset. AgFields and SWAT recall reject the reserved family when positional execution is required. Standalone cleanup remains available.

## State and regression coverage

| State | Evidence |
| --- | --- |
| Current release | Both JSON and native responses expose true booleans and integer version 1. Both Palouse presets and the available model identify 261222. |
| Retired selection or unavailable installation | Disabled saved selection, unchanged passes and chemistry sentinels, no job hint, no contrast reset and no AgFields invalidation. |
| Current selection with an old baseline | Require a fresh run. The old citation survives selection changes. |
| Complete 261221 and 261220 reports | Require the exact 1.3.2 model and its daily and optional annual inventory. Keep 261220 readable without a DOI. |
| Mixed, hostile, incomplete or changed data | Withhold links. Preserve unrelated report content and reject invalid execution. |
| Restored project | Real 1.3.2 archive readback, generation and contrast ZIP tests, altered annual file and rendered report coverage. |

The original controls and sediment defaults remain unchanged. No new selector or migration. Performance guidance stays linked to the measured 1.3.2 histories.
