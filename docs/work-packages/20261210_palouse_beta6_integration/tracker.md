# Palouse beta 6 integration tracker

| Work | Status | Evidence required for closure |
|---|---|---|
| Baseline and treatment inventory | Assessed | [32 keys and 16 templates](artifacts/management-inventory.csv) |
| Executable defaults and TOML-only cutover | Scope confirmed; implementation pending | Sidecars, readback, native reference case and HBP routing |
| Soil and management injection | Proposed | ADR, per-OFE provenance, single/multi-OFE and scenario checks |
| Crop calibration | Open for every key | Targets, fitted values, fertilizer response, holdout yield and soil N by date/depth |
| Regional experiment | Open | Coverage reconciliation, budgets, observed/simulated comparisons and revision 6 deltas |
| Study re-release | Open | Grower-unit report, verified figures, Usersum sync and rendered links |

First implementation task: reproduce one Forest reference case with the WEPPpy-generated schema 1 inputs, then verify the same preparation path on two distinct Palouse soils. See the [active plan](prompts/active/implementation.md) for the sequence and the [brief](package.md) for parameter ownership.

Four-agent [implementation readiness review](artifacts/implementation-readiness-review.md) completed. All ten findings were accepted and assigned [milestones and closure checks](prompts/active/implementation.md#accepted-review-findings-and-required-evidence). Both Palouse Agriculture presets target beta 6. Implementation and validation are pending.
