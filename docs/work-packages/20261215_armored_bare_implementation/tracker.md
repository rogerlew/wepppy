# Armored Bare implementation tracker

2026-12-15 21:14 UTC. Opened on 9ca4b4600. The previous work stopped at design. See the [execution plan](prompts/completed/implementation.md).

2026-12-15 21:20 UTC. Rechecked original and warm sidecar/file identity against the October 2026 SSURGO digest. Each group of 193 produced 157 matching components, five other components and 31 unavailable soils. Kept the input survey, soil service and projects read-only. Replayed H547 in scratch and checked four controls and two additional joint interventions. See [pilot evidence](package.md#blackwood-pilot-decision-evidence).

The existing Soil controller's 11 Jest tests passed using the installed checkout's Jest binary against this worktree. Broad wctl preflight found a Node lock mismatch, missing native parsers and missing comrak. The isolated Python profile ran after installing the repository's pinned comrak-ext 0.2.8 into ignored .wctl-test-runs/armored-deps and passing -o pythonpath=.wctl-test-runs/armored-deps. The first run reached 178 passes before the preexisting interfaces menu expectation omitted Variable Channel Critical Shear Calculator (test_pure_controls_render.py, line 3531). No implementation edits were present.

2026-12-15 21:40 UTC. Operator selected the full opt-in pilot with two independent reviews, 90% initial ground cover, 90% lower Kr, unchanged conductivity, low erosion and limited plant transpiration. The [decision](artifacts/20261215_contract_decision.md), [reviews](artifacts/20261215_contract_reviews.md) and [ADR-0179](../../adrs/ADR-0179-armored-bare-pilot.md) form the pre-implementation checkpoint.

2026-12-15 21:41 UTC. Standalone checkpoint 1880d936a1741842774b580af88e155b3200ec0d precedes implementation.

2026-12-15 21:46 UTC. The focused unmodified baseline passed 275 tests. Began runtime changes after that run.

2026-12-15 21:59 UTC. Catalog, release screen, assignment and rollback, configuration, form, report and worker code installed on the task branch. Source recheck found and corrected early builder exits, fallback loss of original MUKEY, buffer and custom-map handling, stale finalization, rollback ordering, area conversion and report refresh. The sorted multi-root helper now takes the same lock order as treatments.

2026-12-15 22:05 UTC. Both independent reviewers approved after fixes. A private Blackwood copy produced prepared inputs for all 586 hillslopes. An early scratch harness lacked a multiprocessing main guard and fell back to fork. The retained guarded harness uses direct preparation for H547, refreshes the current management catalog and regenerates derived profiles for a fair three-way comparison. Both repeated model output tables matched. The only on-to-off input difference against clean off was the soil build timestamp.

## Verification

- The [correctness and user experience review](artifacts/20261215_correctness_review.md) and [security review](artifacts/20261215_security_review.md) record independent dispositions and scope limits.
- Host pytest with a disposable loopback Redis passed 424 tests with four skips. This covered the Landuse and Soils controller suites, WEPP prep service, Disturbed lookup and treatment artifacts, management maps, sidecars, pilot decisions and canonical archive recovery. An earlier pass lacked Redis and exposed one constructor double missing the raw config reader. The repeat used the actual Redis service and a corrected double that checks a true config seed. A separate run passed all five Armored Bare writer cases including the added mixed Shrub and Armored Bare management, soil and PMET case.
- The isolated Python profile passed 127 route, template, RQ mutation, archive, mapping, pilot, lookup and controller checks before the final mixed-segment test. Test counts overlap across runs.
- Frontend worktree ran npm ci with legacy peer dependency resolution after ordinary npm ci reported missing peer lock entries. No manifest changes. Controller generation, wctl run-npm lint, wctl run-npm test -- --runInBand and the subsequent Node checks passed. Jest reported 1,140 tests in 130 suites. Chromium loaded rendered Soils forms and the real DOM, form and soil controller scripts with local transport and job adapters. Unchecked and checked sent one false or true. Hidden, read-only and incompatible modes sent no field. Replacing the report updated the checkbox and applied area.
- The RQ graph tool regenerated only source line numbers. The task checkout passed the dependency graph check with 154 edges. No new queue edge or job type. No live production queue work. wctl check-test-stubs and both wctl run-stubtest modules passed. Direct stubtest against this checkout passed both modules from an isolated working directory, matching the wrapper. An initial in-repository mypy invocation also pulled in unrelated existing type errors. Shifted the line references of five existing prep exception boundaries. The changed-file broad exception check then passed.
- Full wctl run-pytest tests --maxfail=1 stopped at preflight before test collection. The borrowed runtime has mismatched installed Node dependencies, lacks shape_parser_cli and geoparquet_parser_cli with provenance, and lacks comrak. The scoped Python profile used the pinned comrak package described above. No claim of a full suite pass.

## Release boundary

The local opt-in implementation and paired model test are complete. No production preset was activated. Separate deployment qualification must verify authenticated project creation, session reload, actual queue scheduling and concurrent edits, Browse and Download and failure visibility in the target runtime. See the [project records contract](../../ui-docs/contracts/armored-bare.md#project-records-and-recovery). No new deployment workflow or changed permission was introduced.

2026-12-15 22:08 UTC. Closed the local implementation. Final isolated run passed 132 checks, including the custom-directory regression and five Armored Bare prepared writer cases. The selector excluded 238 unrelated treatment tests covered in the host run. Worktree validation passed. Documentation lint and whitespace checks passed. The [execution contract](../../ui-docs/contracts/armored-bare.md), [parameter ADR](../../adrs/ADR-0179-armored-bare-pilot.md) and [paired model results](package.md#prepared-inputs-and-reversal) are the handoff references.
