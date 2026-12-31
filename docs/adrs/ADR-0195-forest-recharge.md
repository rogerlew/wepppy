# ADR-0195: Treat deep seepage as a permanent stream loss in Forest GW7a

Status: Accepted for the verified GW7a pair
Date: 2026-12-28

## Context

The GW7 adapter supplied a regional aquifer that could return deep seepage to the gauge. That confounded shallow recession with a second delayed source of streamflow.

## Decision

Use daily hill recharge and the watershed-owned shallow store for eligible GW7a generations. Remove the regional return table. Keep historical generations reproducible with their original pair.

## Decision provenance

The project operator and Codex discussed groundwater in the Blackwood work session on 28 December 2026 (PST, exact decision time unavailable). The operator specified one-way deep loss. Codex implemented the adapter in `cb121cf63` that evening.

## Change summary

The fraction of ordinary shallow drainage returned locally is f. The remaining fraction (1 − f) now exits to the deep aquifer permanently. Overflow still reaches the stream. With no explicit reach overrides the paired model uses 100 mm basin-equivalent capacity, 30 days turnover, full local return and empty initial storage. Full return gives zero ordinary deep loss. The runner retires the aquifer argument and requires watershed v3 and channel groundwater v2.

## Rationale

A permanent loss has a distinct water balance and can be separated from shallow stream delivery in gauge and sediment studies.

## Alternatives considered

Keeping the second return path would count a deep loss as future stream supply. Inferring a deep loss from low flows alone would leave storage and recession poorly constrained.

## Consequences

Nonzero seepage can reduce streamflow available for transport. These defaults do not establish groundwater calibration for other watersheds.

## Evidence

See the [GW7a comparison, migration and checks](../work-packages/20261228_forest_gw7a/package.md) and [prepared-project contract](../schemas/forest-native-contract.md).

## Risk and rollback notes

Reject mixed generations or failed water balances. Restore the prior selected generation with its matched executable and inputs. Rebuild all hill passes when moving from HBP 2.x to 3.0.

## Implementation notes

Preserve validated HBP 3.0 hill identities for changes limited to watershed controls. Keep the gauge, interval and restart contracts together.
