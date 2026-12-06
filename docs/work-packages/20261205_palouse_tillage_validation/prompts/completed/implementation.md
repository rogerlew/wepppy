# Qualify Palouse tillage with the production workflow

## Purpose and progress

A maintainer can run the three shipped tillage treatments against identical regional inputs, inspect what WEPP consumed and see whether annual and long-term outputs follow the expected direction. Use the [study specification](../../../../schemas/palouse-tillage-validation.md) as the durable contract.

- [x] 2026-12-05 UTC — Document the proposed matrix, production ownership and qualification criteria.
- [x] Prove one case through an ordinary project and its queued workflow.
- [x] Implement the opt-in harness and validation of consumed artifacts.
- [x] Execute the complete matrix, reproduce the report and complete implementation review.

## Milestones and acceptance

1. **Trace one project.** Use mulch till for the sentinel because it exercises the production interpolation. Start with the effective Palouse preset and a disposable single-OFE crop project in the paired runtime. Inspect the Landuse assignment operation, the normal run submission and its prep, run and interchange stages. Trace through `wepppy/nodb/core/wepp_prep_service.py`, `wepppy/nodb/core/wepp_run_service.py`, `wepppy/nodb/mods/palouse_ag/conductivity.py` and `wepppy/nodb/mods/weppwq/palouse.py`. Verify the installed native symbol and both management-owned WQ and hillslope execution. Check the paired Palouse conductivity API and Gregorian HBP calendar capability in the worker runtime. Capture native outputs before optional interchange cleanup. Record which shared entry points the study will call. Resolve any release mismatch on the actual target revision before claiming fidelity.
2. **Build matched fixtures.** Create a manifest for the specified stations, survey units, retained upstream climate/soil data and fixed single-OFE geometry. Use the normal station climate builder and select each map unit via `SoilsMode.Single`, `single_selection` and Build Soils. Uploaded soil bypasses the tillage path. Build real isolated project snapshots with supported operations and persist the effective catalog assignment. Confirm a subsequent reload and rerun yield the same scientific inputs. Make an ordinary queued project and the harness agree for one matched case on consumed decks, selected chemistry receipt/output and decoded annual values before scaling. Trace the ordinary `modify-landuse` and `run-wepp` operations through the staged preparation and `_run_hillslopes_rq`; include `_build_hillslope_interchange_rq` and annual watershed-loss interchange. A prerequisite failure should identify the missing input or incompatible release.
3. **Run and observe.** Implement an opt-in runner; a proposed invocation is `python -m tools.palouse_tillage_validation --output <new-directory>` from the repository root. Case directories own fresh inputs/outputs. On retry start in a new directory or verify complete provenance before accepting any reused source fixtures. Read prepared artifacts and production-decoded outputs per the spec. Add narrowly targeted checks for a missing treatment/year, duplicate identity, zero-event year and a reported directional reversal. Check native units and agreement for the mulch sentinel case.
4. **Report and review.** Execute the 36 cases. Retain the manifest, case/annual tables, report, production parity witness and hashes sufficient to locate and reproduce larger artifacts. Retain compact evidence under `artifacts/qualification/<study-id>/`. The manifest binds the case ID, input/output relative paths, SHA-256s, host-independent artifact locator, revisions, selection, job/attempt IDs, units and precision. Preserve controlled access to large project artifacts. Regenerate the published tables and Markdown from the retained case and annual data, record validation commands and residual limitations, and obtain independent review before marking implementation complete. No existing user project needs updating.

## Surprises and discoveries

The earlier prototype invoked the production soil worker but assembled management and native decks itself and ran without management-owned chemistry. This established candidate fixture availability. Production acceptance starts at milestone one.

## Decision log

2026-12-05 UTC — The owner specified validation of production tillage and conductivity through shared implementation. The harness must follow the user-facing workflow, without an independent decision table or alternate-conductivity runs. Use Disturbed's matched comparison/report design. Numerical reversals belong in the report.

## Outcomes and retrospective

Planning review belongs in the sibling review artifact. The assembled beta 5 candidate completed 36 projects plus an independent queued repeat. Both long-term outcomes showed strict order across all 12 matched cases.

2026-12-05 UTC — Independent design reviewers corrected the synthetic calendar assumption, named the common annual report reader, tightened source/geometry selection and expanded the parity witness. All planning findings are recorded in the [review disposition](../../artifacts/design-review.md). See the [runtime review](../../artifacts/implementation-review.md) and [qualification](../../artifacts/qualification/regional-20261206/README.md).

2026-12-06 UTC — Completed all four milestones. The private Redis queue exercised the production run-Wepp child graph. The sentinel exposed the stale beta 4 guard and the need to pair the conductivity kernel with the chemistry decoder. The validation used the real delineated geometry and native 1–30 calendar. The resulting tables reproduced from the archived numeric inputs.
