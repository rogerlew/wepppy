# ADR-0183: Forest prepared watershed controls and reporting parameters

Status: Accepted  
Date: 2026-12-18

## Context

The 50,000-hill CRLF TOML sizing control reached 4.23 MiB. The positional 2 MiB bound would exclude a valid workload.

## Decision

Read at most 8 MiB plus one detection byte for pw0.run.toml. Accept exactly 8 MiB. Require positive integer years and a nonempty inputs.hillslopes_block with unique integer hillslope_id values covering 1 through count. Reject competing controls. Keep the 2 MiB positional limit and WRT-01 arithmetic and metadata unchanged.

## Decision Provenance

The operator approved R3 at 01:25 UTC on 2026-12-18 in the integration discussion and confirmed R5 at 01:35 and R6 by 04:47 UTC. Codex records the implementation contract.

## Change Summary

The new format uses the next power of two covering the measured deck. Explicit hourly or daily selection replaces marker inference for Rust. The [native contract](../schemas/forest-native-contract.md) retains ADR-0163 nutrient boundaries and ADR-0099 physical water weighting. Six daily nutrient means with no detail are the generated default to bound query volume. No model coefficients change.

## Rationale and alternatives

An unbounded read exposes the queue to excess input. Using saved counts can allocate the wrong budget to a checkout. Retaining all layers by default repeats contributions and increases scan cost.

## Consequences and evidence

Test both limits, one byte over, invalid IDs, reordered valid IDs and actual child timeout metadata. Compare unequal-area, leap-year and missing-value cases. See the [sizing evidence](../work-packages/20261217_wepp_forest_rs/tracker.md#verification-log).

## Risk and rollback

Reject unsupported workload before enqueue. Withdraw the native choice if metadata or reporting differs. Preserve historical positional runs.
