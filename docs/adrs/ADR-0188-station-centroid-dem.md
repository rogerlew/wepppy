# ADR-0188: Use project terrain for US station recommendations

Status: Superseded by [ADR-0189](ADR-0189-local-station-terrain.md)
Date: 2026-12-22

## Context

USGS point lookups took 7.6–14.8 seconds on Forest. Most projects already have a digital elevation model (DEM) in meters covering the centroid.

## Decision

For US multi-factor searches in Climate Options, prefer the current project DEM. Use USGS when the DEM cannot provide a valid elevation. See the [station contract](../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search).

## Decision provenance

- The operator approved the change in the WEPPpy session on 2026-12-22 at approximately 18:07 Pacific time.
- The project operator and Codex participated. The operator owns the decision. Codex implements it.

## Change summary

Previously the US centroid elevation came from USGS. Sample the single DEM cell containing the WGS84 centroid after projection into the raster CRS. Accept an unscaled meter band, including normal project rasters without a unit label. Fall back for unusable data. Preserve [ADR-0182](ADR-0182-cligen-station-elevation.md), PRISM, station metadata fallback, candidate pools, distance ordering and weights.

## Rationale

This removes the slowest provider call on a new search and uses the terrain of the project itself.

## Alternatives considered

Caching USGS alone still leaves every new project waiting. Moving the station catalog to another database cannot remove elevation latency.

## Consequences

DEM resolution and vintage can change recommendation order and the initial station on an unset project. Preserve explicit selections and existing climate files. Projects without a usable raster still incur provider latency.

## Evidence

See the [Forest measurements and validation](../work-packages/20261222_station_search_performance/tracker.md).

## Risk and rollback notes

Review unexpected first choices, provider fallback frequency and latency. Revert the source change if sampling is incorrect. Discard DEM observations on rollback before returning to USGS-only reuse. Never infer or reset existing selections.

## Implementation notes

Resample on each server ranking. Bind cached observations to point, source and current DEM elevation. No user-supplied file path, new service or database migration.
