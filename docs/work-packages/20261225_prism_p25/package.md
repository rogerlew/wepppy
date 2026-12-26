# PRISM stochastic temperatures on hillslope 25

Opened 2026-12-26 03:28 UTC. Owner and integrator is Codex for the WEPPpy and wepppyo3 maintainers.

## Problem and scope

The archived amateurish-regimentation project assigns TOPAZ 143 to WEPP hillslope 25. Four days in its ten-year MC CALL ID revision have Tmin above Tmax. Reproduce from the original CLIGEN 5.32300 output and the project rasters. Verify the installed native writer, preserve the source and the historical diagnostic fixture, and protect new builds against recurrence.

Follow the [temperature contract](../../schemas/prism-spatialization-temperature-contract.md) and [prior implementation](../20261013_prism_temperature_ordering/package.md). The complexity budget covers existing writers, regression tests and a disposable project replay. No infrastructure, new dependencies, change to the formula, migration or deployment. Security impact is none. No execution or access boundary changes require dedicated security review.

## Acceptance

Check all 3,652 dates and weather fields, including days with equal source extrema. Require ordered serialized temperatures and unchanged valid days. Verify the exact prepared file and new WEPP output. Check related writers and the other hillslopes for the same failure. A new inversion or unrelated weather change is a regression. Use the full simulation as the observation window. Record the native publication and installation, validation and integration status in the [tracker](tracker.md).

## Outcome

Closed 2026-12-26 04:23 UTC. [Native PR 9](https://github.com/wepp-in-the-woods/wepppyo3/pull/9) covers the existing midpoint correction. [WEPPpy PR 892](https://github.com/rogerlew/wepppy/pull/892) restores immediate selection of the revised hillslope file. The [correctness review](artifacts/20261226_correctness_review.md) records zero inversions in all 61 rebuilt files and fresh WEPP consumption of p25.cli. See the [tracker](tracker.md#results) for the broad timing failure and successful rerun. The original archive and historical diagnostic fixture remain unchanged. No production rollout.
