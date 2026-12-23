# ADR-0182: Compare CLIGEN station elevations in meters and retain station choices

Status: Accepted. [ADR-0189](ADR-0189-local-station-terrain.md) supersedes only the missing-station service fallback.
Date: 2026-12-18

## Context

Mill Creek's February 2025 GRIDMET input files name Dayton 2 SE. The later saved list ranks Walla Walla first. In November 2025, [f739b9d8d](https://github.com/rogerlew/wepppy/commit/f739b9d8d1e57a0e79aa9bf5ce7c361dda6c5967) replaced queries for individual station elevations with cached values when present. The database builder copies the PAR field without conversion. The change treated that field like the meter-valued query and included no ranking regression. Separately, refreshing either list wrote its first result back to the project. The original clicks cannot be reconstructed.

## Decision

Follow the [station contract](../ui-docs/contracts/climate-station-ranking-contract.md). Convert raw catalog feet for ranking. Preserve users' choices while recomputing recommendations.

## Decision provenance

- Decision venue: WEPPpy operator session, 2026-12-18 23:27 UTC.
- Participants present: project operator and Codex. Mariana reported the symptom separately.
- Decision owner: project operator, who requested the ADR, contract-first repair and merge.
- Implementer: Codex.

## Change summary

Replace the difference between raw PAR feet and centroid meters with the absolute difference between PAR elevation times 0.3048 and centroid meters. Retain unrounded precision for ranking. Already metric values from service queries and rasters pass through. Apply this to all three heuristic searches. Initialize empty station choices only. Keep explicit choices across list reads.

## Rationale

The [USDA PAR specification](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/cligen/cligenparms.pdf) defines feet. The CLIGEN 5.3.2 station reader converts feet to meters for CLI output. The raw Dayton value of 1,750 corresponds to 533.4 m and the generated header reports 533 m. A dropdown refresh cannot determine user intent.

## Alternatives considered

Requerying every candidate adds network failure points. Rewriting stored elevations would break raw PAR consumers. Guessing units from magnitude fails for overlapping ranges. Inferring the desired current station from old output would undo intentional changes.

## Consequences

Fresh recommendations and first-time defaults may change. Existing choices, including ones overwritten before the repair, remain selected until corrected explicitly. The fix neither rebuilds climates nor guarantees reproduction of historical service data.

## Evidence

The [Mill Creek run](https://wepp.cloud/weppcloud/runs/mdobre-urbanized-beeper/disturbed9002/) has 3,195 Dayton hillslope inputs. With the 2015 database, centroid (-118.01588464, 45.99546394) and 977.49 m elevation, the original mixed-unit calculation gave Walla Walla 5 and Dayton 12. Correct comparison gives 11 and 7 respectively, with lower scores preferred. The 2016 terrain tiles used in 2025 were unavailable for an exact historical replay.

## Risk and rollback notes

If meter fallback is scaled twice, a choice is lost or a locale regresses, suspend affected rebuilds and revert the implementation through a reviewed PR. Preserve outputs and verify the intended station before rebuilding. Reverting code cannot recover past selections.

## Implementation notes

Use the shared station elevation resolver and NoDb station search service. Keep cached raw metadata and the climate build interface compatible. See the [work package](../work-packages/20261218_cligen_station_ranking/package.md).
