# Assess the outcrop runoff contrast

## Purpose and scope
Measure how typical mapped outcrop soils and adjacent land differ. Separate SSURGO evidence, WEPPpy preparation, weather and management. This is an offline study with no production changes.

## Progress
- [x] 2026-12-21 21:46 UTC. Found October 2026 survey polygons and earlier component checks.
- [x] 2026-12-21 21:57 UTC. Establish real shared edges and record coordinates.
- [x] 2026-12-21 21:57 UTC. Generate the nearest station's 100-year climate, build soils and run matched hillslopes.
- [x] 2026-12-21 21:57 UTC. Validate decks and water results, report gaps and limits.

## Decision Log
2026-12-21 UTC. Select up to 48 previously buildable contiguous-US outcrop keys by stable hash, one per survey, state coverage first, include Blackwood as the anchor. Use the largest polygon part, same-survey soil neighbors with no named outcrop component and the longest shared line. Do not select on runoff or depth. Use one station at the shared edge per pair, identical weather, grade, length and exposure within pairs. Compare ordinary Bare on both, Armored Bare on outcrop, and the reciprocal management sensitivity. Use standard Disturbed 9002 and /workdir/wepp-forest-rs. Evaluate annual surface runoff, annual ET, storage, profile depth and daily runoff. Report failure counts and complete-pair results without tuning to direction.

## Surprises & Discoveries
A surface R record can generate a 400 mm soil input at Blackwood. Check runtime depth separately.

## Plan of work and concrete steps
Use the study worktree and the WEPPpy virtual environment. Run the artifacts in order in a new scratch directory with the October GeoPackage and matching Soil Data Access service. Read the actual station, management, soil, daily water and runoff outputs. Compare paired signs, medians, means, warm-up sensitivity and Blackwood. Retain the individual site results.

## Validation and recovery
Check adjacency length, source keys, selected components, daily coverage, area and water balance. Retain failed attempts and start in fresh scratch when replaying. Never substitute a different station or soil after a failure.

## Outcomes & Retrospective
Completed locally. The pilot reduced modeled surface runoff at all 38 sites. See package.md and artifacts/reproduce.md for decisions, checks and limitations.

2026-12-21 UTC. The 1,800 mm modeled profiles in 34 outcrops and lower runoff under the pilot prompted post hoc depth, leaf area and cover tests. The two management reversals together recovered Bare runoff with lower Kr. The median depth-only change was negligible. The 27-pair slope sensitivity separates terrain from the matched-grade experiment.
