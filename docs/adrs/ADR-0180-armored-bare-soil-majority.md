# ADR-0180: Use selected natural Bare and a verified soil majority

Status: Proposed for local verification, scientific adoption pending

Date: 2026-12-17

## Context

The [pilot](ADR-0179-armored-bare-pilot.md) can give different results when someone selects the same Bare management again. Blackwood hillslope 381 has 33 verified soil cells and 29 mapped Bare cells among 57. Only 28 cells satisfy both conditions.

## Decision

For the local correction, use the selected natural Bare management and require its original verified outcrop map unit on strictly more than half of that hillslope or overland flow element. See the [assignment contract](../ui-docs/contracts/armored-bare.md#pilot-evidence-and-state).

## Decision Provenance

Decision Venue: Codex workspace, 2026-12-17 22:11 PST (proposal recorded)
Participants Present: Project operator and Codex
Decision Owner(s): Operator requested the local fix. Codex proposes the spatial rule pending scientific review.
Implementer(s): Codex

## Change Summary

Replace the mapped joint-majority gate in ADR-0179 with twice the matching soil count greater than all footprint cells. Keep the same test for explicit Bare and Single management. Preserve all other checks, management parameters and preset defaults. Survey component share (90% for MUKEY 1652136, COKEY 28362193) is separate from spatial coverage.

## Rationale

WEPP applies one selected management per modeled unit. Repeating the mapped land-use vote after selection makes a same-key edit change the result. Keep raster agreement visible for audit.

## Alternatives Considered

A separate strict majority for each map would add only 381 and reject the Bare plurality on 591. Dominant soil alone would also add 383 and 532 with minority coverage. Retaining the joint rule reproduces the reported miss. Sediment response does not set the threshold.

## Consequences

A plurality, sparse land-cover data or even zero spatial coincidence can lead to whole-unit protection. An existing valid selection remains authoritative. Missing pixels provide no mapped evidence. Review heterogeneous units for overprotection and compare runoff as well as sediment.

## Evidence

The [Blackwood package](../work-packages/20261217_blackwood_outcrop/package.md) records the archived counts and verification scope.

## Risk and Rollback Notes

If whole-unit protection is unsuitable, uncheck automation and rebuild soils and WEPP inputs. Manual selections persist. To restore the previous automatic rule, revert the classifier change and rebuild.

## Implementation Notes

Retain the original assignment history until rebuild. Keep aligned raster checks, source verification, exclusions, locks and rollback intact.
