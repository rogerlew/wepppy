# Implement native HBP routing for AgFields and verify the Hangman runs

## Purpose and ownership

AgFields users should be able to run sub-fields and route their water and sediment through Concept 1, Concept 2 or Hybrid using hillslope binary PASS (HBP) files. WEPPpy owns executable selection, run-file preparation, orchestration and reporting. The Rust extension in wepppyo3 owns HBP decoding, validation, weighting and serialization. The combined file serves watershed mode 2, which reads hillslope results and routes them to the outlet.

A separate agent owns the WEPP-Forest particle-redistribution fix. Request its source revision, HBP-capable executable pair, matching capability metadata and H181 before/after evidence. Development and fixture testing can proceed independently. Use that release for the final Hangman replay. The historical input, source locations and measured values are in the [H181 trace](../../artifacts/h181-sediment-root-cause.md).

## Progress

- [x] 2026-12-11 UTC. Identified the three December job outcomes, reproduced the H181 event and traced its first negative particle load to Forest OFE 15. Confirmed the same calculation in NSERL.
- [x] 2026-12-11 UTC. A local prototype wrote a combined HBP that the watershed executable consumed in a three-hillslope example. Two focused WEPPpy test modules passed 30 cases.
- [x] Stage 4 and all three watershed schemes verify executable HBP capability and generated output configuration. The Stage 3 crop-loop card writes coefficients into the generated field decks.
- [x] Native aggregation and sediment validation passed 119 Rust tests and a weighted mode 2 watershed replay with the paired local build.
- [ ] Qualify the paired release on the full Hangman project.
- [x] Attempted all three schemes on 261210 and traced Kcb to fresh Concept 2 and Hybrid outlets.
- [ ] Complete Concept 1 and verify all three schemes with the post-campaign build.

## Starting point and compatibility

Inspect the existing uncommitted prototypes with `git diff` and `git status --short` in WEPPpy's `docs/hangman-runs` worktree and wepppyo3's `fix/hangman-agfields` worktree. The latter also contains the new `wepp_interchange/src/hill_hbp_routing.rs`. Historical reports and manifests remain readable. New executions require fresh HBP inputs. Preserve a published result if a retry fails. The existing [PASS contract](../../../../schemas/pass-components-v3-contract.md#agfields-hbp-routing) and [weighted accounting ADR](../../../../adrs/ADR-0018-agfields-weighted-pass-accounting.md) govern compatibility and sediment accounting.

## Milestone 1. Require HBP before execution

In WEPPpy, follow Stage 4 from `wepppy/nodb/mods/ag_fields/ag_fields.py` through the sub-field run template and `wepppy/wepp/interchange/ag_fields_interchange.py`. Follow watershed preflight and run-file generation in the Concept 1, Concept 2 and Hybrid integrators in the same NoDb module. Resolve the executable actually used by each stage and role with the shared runner capability checks. Before launching a process, verify the effective output selection and generated prompts specify HBP. Reject unsupported or inconsistent executable pairs with an actionable error before fan-out or result replacement. Check the new-project defaults and the workflow for selecting a compatible binary on a saved legacy project.

Use exact expected sub-field and parent IDs to verify the fresh HBP inventory. Exercise missing, stale, mixed-format and malformed inputs. Preserve field and sub-field identifiers in the Parquet reports. Include executable identity and PASS family in provenance and freshness checks. Replace any text-header or ASCII nonfinite scans on binary files with native validation.

## Milestone 2. Combine and validate routing inputs in wepppyo3

Complete the native weighted HBP reader and writer alongside `wepp_interchange/src/hill_hbp.rs` and `hill_pass_combine.rs`. Verify compatible source schemas, climates, calendars and particle classes. Apply represented-area weights to water volumes and sediment mass by class, then derive output concentrations using combined runoff volume. Preserve signed deposition, runoff components, physical dates and required format records. Document what the routing-only writer puts in mandatory state records and identify its output as a derived routing product.

Test zero runoff, zero represented area, single and multiple contributors, and incompatible inputs. Exercise H181 with both its negative concentration and its invalid first-class fraction. Reconcile the ADR's narrow subnormal rule with that evidence before accepting the implementation. Reject physically invalid or nonfinite source data with an attributable error. For corrected source data, reparse the output, check daily and full-run mass and water closure, and feed the file to the matching native watershed binary. Retain a case with distinct field and background sources so a copied source cannot pass as a weighted result.

## Milestone 3. Qualify the paired candidate

Build the Python 3.12 wepppyo3 extension and verify its exported functions, release provenance and digest. Pair WEPPpy's native API requirements, startup checksum and image reference with that build. Exercise the installed extension from the normal worker entry points. Start focused tests from the candidate worktrees with the repository's Python-linked Rust test environment and the installed wctl preset.

    cargo test -p wepp_interchange_rust --lib
    wctl run-pytest --profile python -- tests/nodb/mods/test_ag_fields_wepp_runner.py tests/nodb/mods/test_ag_fields_concept1_integration.py tests/nodb/mods/test_ag_fields_watershed_integration.py tests/nodb/mods/test_ag_fields_hybrid_integration.py tests/wepp/interchange/test_ag_fields_interchange.py
    wctl run-pytest tests --maxfail=1

On an isolated copy of the Hangman project, use the corrected Forest build for fresh Stage 4, Concept 1, Concept 2 and Hybrid runs. Retain release digests, selected options, consumed HBP paths, H181 class masses, leaf-job outcomes and fresh daily discharge for outlet element 4847. For Concept 1 parent 1246, capture raw stdout, stderr and exit status to establish the native outcome obscured by the historical text-decoding exception. Record any remaining failure separately. Retry in a fresh attempt directory and verify that the previous successful outputs survive an interrupted attempt.

## Milestone 4. Verify Mariana's Kcb edit independently

Trace the basal crop coefficient (Kcb) from source plant names to the generated coefficient table, the working directory and the plant lookup actually used by each targeted sub-field. Compare 0.95 and 0.5 with one executable, climate, management schedule and routing scheme held fixed. Report the effective values, field evapotranspiration and runoff differences, and the propagated outlet difference over common dates. If propagation fails, repair the first confirmed boundary and repeat. Preserve the existing comparison with USGS station 12422990 as the reference for the 2008–2024 period.

## Surprises & Discoveries

The December Hybrid attempt failed while its published manifest still showed July's success. The December parent directory contains an edited Kcb table, while the inspected AgFields execution directory lacked that file. Neither an old success nor an unchanged outlet series establishes what a new sub-field run consumed.

## Decision Log

2026-12-11 UTC. Roger assigned the Forest producer patch to another agent. Native HBP processing belongs in wepppyo3. Production requires a combined input suitable for watershed routing. Hillslope restart is outside the requested use case.

## Outcomes & Retrospective

The source diagnosis and limited routing prototype are available. Package acceptance still requires the corrected producer, paired native release, all three scheme replays and Kcb input-to-outlet evidence. Update this plan and the [tracker](../../tracker.md) with artifact paths and the validated environment at each milestone.

Revision 2026-12-11 UTC. Replaced the intake checklist with implementation milestones after the upstream source diagnosis and ownership decision.

### Execution update

The operator selected wepp_261210 with a hold on recurrence of negative sediment concentration. H181 passed the raw HBP check. Parent 1246 exposed a separate arithmetic fault in residue decomposition. The Stage 3 crop-loop editor contract checkpoint is 86942717a. The paired native routing implementation is at 4800a56. The WEPPpy candidate includes capability checks, fresh HBP validation and propagation of explicit loop coefficients. The [261210 replay evidence](../../artifacts/261210-replay.md) records the field sensitivity and mode 2 integration results. Full watershed outlet attribution remains open.

The paired full-project replays use the same 261210 release and December source inputs, with Kcb 0.50 and 0.95 at fixed RAWP 0.80. The independent raw concentration monitor checks the HBP from each finished sub-field. Concept 2 and Hybrid routing follow a complete inventory and successful interchange. Parent 1246 is the retained native regression for the separate Forest repair.

The Forest default-branch particle allocation fix at 6b0e8f9ab passed the retained H181 HBP concentration check. The same build reproduced the separate parent 1246 SIGFPE. See “Default-branch sediment fix” in the replay evidence.

### Mixed HBP minor versions

The 261210 watershed reader checks the common schema major and decodes each
shard's minor independently. The AgFields combiner now follows that rule.
Hangman parent 1 combines a minor-0 field with a minor-1 background. At the
manifest's zero background area, the result is minor 0. At a controlled 40%
background share, the output is minor 1. Both input orders passed native
readback over 6,210 days for Kcb 0.50 and 0.95. The paired full-project
replays restarted with the existing negative sediment hold.

Native revision `3d17a9df` passed all 120 interchange tests. A three-hillslope
mode 2 run using `wepp_261210` read 2.0 and 2.1 shards together, including
the mixed-source 2.1 parent, and produced fresh outlet event and loss files.
The deck and outputs are in /home/workdir/hangman-build-tmp/mode2.

### Release decision and remaining acceptance

Roger deferred the Forest release until the current defect hunt is complete.
The [closure checklist](../../tracker.md#final-disposition-and-follow-up-ownership)
records the two completed outlet comparisons, the H281 hold, the H1246 fault,
the PR gates, and the outstanding release qualification. Keep COR-04 active
until generated Concept 1 output verifies the repair. Development-build
regressions and the researcher handoff can proceed during the campaign.


## Final outcome, 2026-12-12

Roger accepted closure on the disposition of Mariana’s report. Both completed
routing schemes demonstrated the field Kcb response at the outlet. Both
Concept 1 failures have retained native evidence. Roger owns the remaining
Forest qualification after the defect hunt. The unchecked release milestones
above describe that handoff. See the [closed package](../../package.md).
