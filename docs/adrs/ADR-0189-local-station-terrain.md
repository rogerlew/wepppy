# ADR-0189: Use only local elevation data for station ranking

Status: Accepted
Date: 2026-12-22

## Context

An external point lookup took 7.6–14.8 seconds in isolation on Forest and could keep a web thread waiting. All 30,885 rows across six bundled catalogs had finite numeric elevations. Project terrain is already available for normal searches.

## Decision

Supersede the remote fallback in [ADR-0188](ADR-0188-station-centroid-dem.md) and the missing-station lookup in [ADR-0182](ADR-0182-cligen-station-elevation.md). Use only project terrain or an explicitly supplied meter value for the centroid and PAR feet converted once for stations. Continue with the existing unavailable-data scoring when elevation is missing. No remote elevation client, public client export or opt-in remains.

## Decision provenance

The project operator requested permanent removal in the WEPPpy session on 2026-12-22 at approximately 21:05 Pacific time. The operator made the decision and Codex implements it. Both participated.

## Change summary

US projects with unusable terrain and direct callers without a supplied observation previously attempted a network query. They now use the existing unavailable-elevation tie order. Missing station heights rank with unavailable differences. Preserve regional terrain sampling, PRISM, scores for valid inputs, weights, units, candidate pools and saved choices. Ignore historical observations unless sourced from matching current terrain.

## Rationale and alternatives

A shorter timeout or optional remote lookup would preserve dependency on a slow service. Current local inputs suffice. Rejecting a project without terrain would prevent a useful search.

## Consequences

Recommendations and first choices may change for incomplete input. Existing selections and climate files remain intact.

## Evidence

See the [contract decision](../work-packages/20261222_local_terrain/artifacts/20261222_contract_decision.md) and [ranking contract](../ui-docs/contracts/climate-station-ranking-contract.md).

## Risk and rollback notes

Check missing inputs, old observations, rendered selection and generated CLI output. Correct regressions in source through review. There is no runtime restoration setting.
