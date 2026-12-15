# Assess Armored Bare for Disturbed

## Purpose and scope

Find where a distinct bare-rock treatment could prevent spurious sediment sources without changing mapped vegetation. This review provides evidence for a decision, with no edits to models, runs or defaults.

## Progress

- [x] 2026-12-15 17:32 UTC. Locate the Blackwood controls and generated files.
- [x] 2026-12-15 17:39 UTC. Check national soil records and overlap with Blackwood bare land.
- [x] 2026-12-15 17:42 UTC. Check parameter physics, implementation paths and validation needs. Publish and lint the assessment.

## Surprises & Discoveries

The archived outcrop soil contains estimated soil properties. The forest comparison changed both erosion and water balance.

## Decision Log

On 2026-12-15 Codex separated classification from hydraulic calibration because a map label gives no infiltration measurement.

## Outcomes & Retrospective

The screen identified one qualifying unit in Blackwood. Only H547 has majority joint support. All eight routes completed and the control reproduced the study. Reduced rill erodibility preserved runoff but worsened flood-load deficits. The review recommends an opt-in pilot with independent exposure checks.

## Context and milestones

From /workdir/wepppy-armored-bare, inspect ../wepp-forest-rs/docs/work-packages/20261215_blackwood_sources/forest/README.md and the parent package.md for modeled histories and gauge windows. Compare the five IDs with /wc1/runs/th/throbbing-sylvan/wepp/runs/p535.sol and its peers. A map unit key (MUKEY) links soil polygons to one or more component records. Count exposed bedrock components and cross-tabulate mapped bare land with these units using the archived input grids. Compare mixed units against unit 1652136. Trace land use and soil lookup in wepppy/nodb/mods/disturbed/disturbed.py and the input consumers in the Forest sources. Review the survey definitions, field studies and model evidence separately. Write the conclusions, remaining uncertainty and proposed checks in package.md.

## Validation and recovery

Use read-only SQLite on /workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg and the existing /workdir/wepppy/.venv/bin/python for the raster check. Require matching grid definitions, checks against the study IDs and a national comparison of selection methods. Keep reproducible instructions in the package. Rerun on the same inputs after any interruption. Run wctl --project-dir "$PWD" doc-lint --path docs/work-packages/20261215_armored_bare and check git diff --check. No new service, dependency or runtime interface is required.

Initial plan on 2026-12-15 for a read-only assessment.

Revision at 17:39 UTC. The current code 31 template differs from the archive. Recreate the calibrated history with that template and test separate parameter changes using artifacts/replay.py and artifacts/route.py. Accept only if baseline hillslope and routed totals reproduce. Archive and review the results as sensitivities.

Closed 2026-12-15 17:42 UTC. Reproduction commands and retained outputs are in package.md under Reproduce. This closes the assessment only.
