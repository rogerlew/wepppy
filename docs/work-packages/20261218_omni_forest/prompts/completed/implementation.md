# Run Omni scenarios and contrasts with WEPP-Forest

## Purpose / Big Picture

A modeler selects Forest on an eligible baseline, runs an alternative treatment in Omni and compares the watershed response when only selected hills receive that treatment. Verify the comparison in the actual project page and downloaded tables. Changing the selected group must not repeat hillslope simulation or alter the baseline or treatment.

This is the completed ExecPlan under docs/prompt_templates/codex_exec_plans.md. Keep the four tracking sections and [tracker](../../tracker.md) current. Implementation authorized December 19 UTC. Carry the milestones through verification and review.

## Progress

- [x] 2026-12-19 05:59 UTC. Inspected merged WEPPpy PR #855 and the native interfaces. Reproduced a two-source watershed and wrong-ID rejection with the installed 1.2.1 pair.
- [x] 2026-12-19 06:07 UTC. M1. Agree on the application contract and reproduce the application gaps.
- [x] 2026-12-19 UTC. M2. Implement direct, pooled and sequential execution. Verified two Agriculture scenarios. Keep a dependent fire case in M4.
- [x] 2026-12-19 UTC. M3. Verified both baseline and sibling controls with 27 exact routed table comparisons.
- [x] M4. Verified freshness, browser reports and downloads, daily balance, cancellation, retry, and baseline and completed-project restore.
- [x] 2026-12-19 UTC. M5. Live worker replay and independent correctness and security review.
- [x] 2026-12-19 UTC. M6. Vendor Forest 1.2.2 and repeat the mixed-source and worker comparisons.
- [x] 2026-12-19 UTC. Qualified manual chemistry, 56 OFEs across 18 hills, authenticated browser submissions and downloads, failure after loss and HTTP retry. See [field replay](../../artifacts/20261219_workflow_replay.md).
- [x] 2026-12-19 UTC. Verified cancellation and pre-scenario archive restore. The first completed-project ZIP attempt exposed the November shared-input regression, repaired in the follow-up below. See [recovery](../../artifacts/20261219_recovery.md).

## Surprises & Discoveries

While five stream-order watersheds were routing, the query catalog indexed a partial native Parquet file. Excluding private native staging from catalog discovery and reads allowed the dependent mulch summary to finish with zero model reruns. See [field evidence](../../artifacts/20261219_fire_selection.md).

The first browser replay admitted a contrast during a queued source change. The post-loss failure probe found an early child receipt and an obsolete downloadable summary. The revised admission, finalization order and summary refresh were checked against each reproduction.

The reissue retains the selector and filenames. The tag, sidecars and executable digest identify 1.2.2. One application return-period table changed only the order of events tied at the same rank and value. All 7,765 records matched after sorting.

The [direct experiment](../../artifacts/routing-probe.md) produced 12.028358166 tonne/yr at the outlet with hill 1 from A and hill 2 from B. All 14 Parquet tables matched routing after a fresh joint batch. Either unmixed source gave a different result. Forest 1.2.1 already accepts an explicit pass path per hill.

The WEPPpy adapter expects a local hillslope generation even for a watershed-only retry. An Omni contrast has no such generation. In addition, current scenario preparation relies on parent climate and slope paths that Forest controls do not consume. RQ leaves lack the admission metadata checked by forest._check_job. The first application reproduction failed on missing p1.cli. The real cumulative builder also excluded TOPAZ 21 with zero surface runoff. Subrunoff_mm selected the intended hill without modifying the ranking rules.

## Decision Log

2026-12-19 UTC, superseded by the operator’s archive follow-up. Retain the project archive link policy and the existing Omni shared inputs. A completed-project ZIP requires an agreed representation for restoring those inputs. A baseline archive can be restored and the scenarios regenerated today.

2026-12-19 05:59 UTC. Use full native execution for scenarios and the existing watershed command alone for contrasts. One binary hillslope pass (HBP) represents a whole hillslope. A contrast switches the source of that whole pass at each numeric WEPP ID. This retains the complete modeled hydrograph. No mixing of daily summaries, numerical weighting or decoding pass records in WEPPpy is needed.

2026-12-19 UTC. Compare compact source and file identities, reusing existing release verification. Recheck content only for replaced files. Keep full numerical and source comparisons in tests. See [review dispositions](../../artifacts/20261219_contract_decision.md#independent-review-dispositions).

2026-12-19 UTC. Include the published performance release in this work package. Preserve existing schema and pass compatibility. Use the current trust anchors and verify temporary storage requirements at qualification. Avoid imposing application concerns on the ordered writer. Use the fixed native inventory, optional timing and explicit unsupported choices recorded in the checkpoint.

## Outcomes & Retrospective

The November archive hardening rejected links created by Omni. Canonical ZIP links and validated restoration now preserve the shared inputs. The final Forest round trip retained all 173 checked file digests, all 13 links and all 11 report rows. Unchanged submission launched zero model jobs. A changed archived loss remained stale. See [completed archive evidence](../../artifacts/20261219_completed_archive.md) and the [archive security review](../../artifacts/20261219_archive_security_review.md).

Field tests verified all four selection modes, including all 350 pass selections across five stream-order watersheds. A fresh Fortran scenario and contrast produced the legacy 11-row summary. Chromium downloaded the return-period CSV and its values matched both sources at two ranks.

The multi-OFE reference matched 14 routed tables and all 36 source digests. Browser and worker results, recovery and remaining acceptance limits are recorded in the tracker.

[The 1.2.2 replay](../../artifacts/20261219_vendoring_122.md) matched all 27 routed tables and both concurrent batch outputs. The versioned release links now distinguish revision 1.1 from the prior report.

Forest 1.2.1 completed real pooled and sequential jobs on disposable Palouse projects. Unchanged submissions launched zero leaves. Wrong selections failed before reset and succeeded on retry. The [qualification record](../../artifacts/20261219_qualification.md) separates the worker results, Flask checks, prior suite failure and remaining workflow coverage.

## Context and Orientation

Start from the task worktree containing this plan and record its base relative to origin/master. The investigation used 234166eb12eebb79f1ebd862be747f43ee59d705. Read root and nearest AGENTS.md files and the contracts below. Keep the closed 20261217_wepp_forest_rs package historical. Work on disposable copies with the repository's isolated wctl workflow. Do not change a shared checkout, running project or upstream release.

The baseline is the original project. Scenarios live under _pups/omni/scenarios/<name>. Each clones project settings and builds its own management and soils. A contrast lives under _pups/omni/contrasts/<id>. It combines results from two completed sources, either of which may be the baseline. TOPAZ IDs identify geographic hillslopes. The watershed translator maps them to the contiguous WEPP IDs used in routing. An overland flow element (OFE) is a segment within a hill. Never split a hill by OFE for a contrast.

Use wepppy/nodb/mods/omni/ for the Omni modules below. The HTTP entry points in wepppy/microservices/rq_engine/omni_routes.py prepare requests. Redis Queue jobs in wepppy/rq/omni_rq.py support pooled leaves and a sequential scenario path. Both meet direct calls in omni_run_orchestration_service.py. The adapter in wepppy/nodb/core/forest.py connects saved project settings to wepp_runner/forest_controls.py and wepp_runner/wepp_rs_runner.py. Validate project authority, identity and freshness there. Forest owns physics, pass layout semantics and calendar validation.

## Plan of Work

### Milestone 1. Agree on the application contract

Read docs/standards/contract-first-change-standard.md. In docs/schemas/forest-native-contract.md replace the blanket Omni exclusion only for qualified combinations, initially marked proposed. Reconcile docs/schemas/omni-baseline-contract.md, omni-sbs-freshness-contract.md, wepp-run-input-contract.md (WRT-02), wepp-wq-contract.md, wepp-executable-selection-contract.md and the return-period-omni-scenarios-contract.md under docs/ui-docs/contracts. Write the compatibility and regression plan for new run state before editing code. Preserve existing stored keys, feature access, lock boundaries, supported Fortran choices, historic read paths and invalid saved settings. Distinguish an enabled module from an actual execution request.

Create an eligibility and output matrix using wepppy/weppcloud/templates/controls/omni_contrasts_pure.htm and Omni.contrast_output_options. Yearly loss is required. Event output defaults on. Forest writes ebe_pw0, chan.out, chnwb and soil_pw0 Parquet even if Fortran switches are off. Map tcr_out to outputs.outlet_timing, including no qualifying event. The current inspector only permits format. Confirm the native UI and retention policy with the operator before changing option semantics. A plot_pw0 request has no corresponding output. Explain how to correct it without erasing saved options or choosing another binary. Record a separate Forest request only for agreed missing writer features.

Capture pre-change direct and worker failures on a disposable eligible continuous project with a completed baseline, at least two distinct mapped hills and an actual treatment. Include baseline-to-child and child-to-child selections. Start with hourly non-breakpoint, unimpounded MC4 and 600 s routing. Verify actual management, slope, climate, soil and channel files. Reproduce the CLI reference. Retain these controls and agreed numerical tolerances before editing the producer.

### Milestone 2. Complete native scenarios

Follow OmniRunOrchestrationService._run_omni_scenario, omni_clone_contrast_service.py and omni_mode_build_services.py. Preserve the existing undisturbed and burned baseline rules, soil burn severity (SBS) map receipt and dependency ordering. Validate the parent selection before destructive clone reset. In wepppy/nodb/core/wepp_prep_service.py a nonempty slp_relpath skips single-OFE slope preparation, while forest.prepare names child-local p<ID>.slp and p<ID>.cli. Materialize the authorized inputs in the child or use an equally narrow binding justified by measurement. Keep forest_controls.input_target strict for ordinary projects. Inspect generated TOML and every referenced file after the treatment and optional inputs settle. Never share writable diagnostics, controls or outputs.

Exercise uniform low, moderate and high fire, uploaded SBS, undisturbed, thinning, prescribed fire, mulch with a burned dependency and agriculture. Cover daily and hourly, one and multiple OFEs and Palouse management-generated and manual water quality where supported. Verify the selected chemistry files actually exist in the child. Cloning NoDb state alone cannot supply manual inputs. Check 9005 revegetation explicitly against Forest v1 inputs.rap, cover, fire date and simulated fire. Current forest.prepare does not bind these fields. Do not silently run without required treatment inputs. Withhold unqualified cases with actionable feedback. Preserve simple phosphorus exclusions.

Bind bounded admission data to the correct child and attempt for pooled and sequential paths. Recheck the requested release, mapping and dependency before resetting or launching. Do not borrow another job's metadata or disable _check_job. Preserve parent job tracking, timeout, cancellation and per-scenario thread allocation. Run one quiet hillslopes batch for all numeric IDs. Skip the unconditional run_wepp_hillslope_interchange and legacy .out cleanup for native results. Reuse native routing, TotalWatSed3, water balance and completion in wepppy/nodb/core/wepp_run_service.py. Publish required summaries, return-period inputs and interchange documentation before marking read-only. Verify the scenario and a dependent treatment both open, and unchanged reruns launch no model processes.

### Milestone 3. Route only the selected watershed

Trace omni_build_router.py, omni_contrast_build_service.py and omni_mode_build_services.py through build_contrast_mapping. Exercise cumulative selection, stream order, user-defined areas and user-defined hillslope groups. Preserve thresholds, pair direction, landuse skips, missing slots and stable IDs. Read the tab-separated sidecar in omni_state_contrast_mixin.py. Its values are extensionless H<ID> stems. Reject malformed or duplicate entries before dictionary collapse. Resolve each entry against the two allowed source roots and translator. Require complete one-to-one TOPAZ and WEPP coverage in numeric order. Test shuffled input, moved projects, historical omni/ paths, wrong IDs and unauthorized paths. The existing relocation check only tries .pass.dat. Prefer rebuilding ambiguous sidecars from authoritative selections.

In omni_clone_contrast_service.py run_contrast currently links parent files except pw0.run and pw0.err, writes a positional control through Wepp._make_watershed_run and calls the generic runner. Branch before reset, linking and cleanup. Keep terrain and channel settings from the approved baseline and merge landuse and soil Parquet using the same selected TOPAZ IDs. Stage only required inputs. Never link a parent pw0.run.toml, event triggers or writable files. Contrast routing consumes no chemistry inputs. Preserve both sources even when delete_after_interchange is true. Bypass _rerun_hillslopes_for_contrast_scenarios for Forest. An incomplete source requires an explicit source rerun.

Add a narrowly scoped contrast route alongside forest.run_watershed and ForestRunner.watershed. Accept an ordered selection bound to source generations and authorized HBP paths. Generate a regular contrast-owned pw0.run.toml with one inputs.hillslopes_block entry per ID. Use only derived, authorized relative pass paths, private runs and output roots and the existing quiet supervised watershed command. Keep ordinary pass bindings strict. Check source completion and identity at admission and publication. Prevent a changed source from publishing a current result. Reuse trusted file identities and digests and measure repeated work across large selections. Do not traverse every source table per hill or reimplement Forest's pass checks.

Verify the required routed inventory and optional timing in the fresh destination. Bind completion to the source attempts, mapping, sidecar, control, output choices and fresh routed products in application-owned state. Reuse existing contrast dependency state where possible. Never fabricate H.reporting.json, require a local Generation or call hill water balance or TotalWatSed3 for a contrast. Preserve the Fortran pathway. Compare with direct mixed routing and a fresh joint reference. Assert zero hill launches and unchanged source artifacts.

### Milestone 4. Publish and invalidate only the affected results

Check Wepp.has_run in wepppy/nodb/core/wepp.py. A native contrast without H.reporting.json can fall through to legacy loss-only readiness. Use explicit native contrast completion. Cover Omni.ran_scenarios, scenario_run_markers, _contrast_run_status, _contrast_dependency_entry, omni_station_catalog_service.py and the duplicate dependency logic in omni_rq.py. Existing README markers, loss hashes and RedisPrep timestamps alone cannot detect a switched release or replaced generation. Preserve SBS content checks, stream-order settings and existing skip behavior. Check unchanged reuse and invalidate only affected entries on changed source, executable, output choice, mapping or selection.

Exercise omni_artifact_export_service.py against scenarios.out.parquet, scenarios.hillslope_summaries.parquet, scenarios.channel_summaries.parquet and contrasts.out.parquet. Read back labels, TOPAZ joins, years, units, class data and numerical outlet losses. Verify the real comparison, status, downloads, dry run and report pages. Check independently ranked scenario return periods. Omni._post_omni_run currently attempts refresh_return_period_events in wepppy/wepp/reports/return_periods.py, which waits for both events and TotalWatSed3. Avoid that wait for watershed-only contrasts. Test incomplete native losses before Loss can fall back to text conversion. Keep failed and stale results out of fresh summaries, including failure-tolerant RQ batches, while retaining access to historical projects.

### Milestone 5. Verify workers and review

Use isolated services matching production identity, groups, mounts, umask, configuration and orchestration. Exercise a real project through the UI, both run endpoints and the contrast dry run. Check the saved task tree, stage ordering, conflict checks, finalizer behavior and actual leaf timeout metadata in wepppy/rq/job_info.py. Retain WRT-02 workload calculation once per nonempty coordinator, before affected child allocation. Keep existing thread budgets including concurrent contrast leaves. Measure launches, time, memory, disk spill and duplicated I/O. Repeat after source replacement, cancellation, a failure after loss publication and a successful retry. Verify no mutation of unrelated projects.

Update affected user, operator and developer guidance. Obtain dated independent correctness and dedicated security reviews under artifacts using docs/prompt_templates/correctness_review_template.md and security_review_template.md. Cover containment, sidecar and link changes, project access, valid shared inputs, worker deadlines, publication races and recovery. Resolve all medium and high findings and rerun affected checks before closing.

### Milestone 6. Vendor the same-name reissue

Follow the [installation contract](../../../../schemas/forest-native-contract.md#installation-and-choices). Verify the versioned tag, main ancestry, public archive, notes and checksums. Install the Linux pair and matching metadata, refresh digest pins and user-facing release links, then run the direct probe, focused tests and both worker modes. Compare against the retained 1.2.1 evidence. Keep deployment separate.

## Concrete Steps

Run from the WEPPpy task worktree. Inspect current guidance and installed pair, then run the Bash block in [the probe](../../artifacts/routing-probe.md#reproduce) with its matching version. If adopting a newer pair, keep the original reference intact and retain a separate comparison. Use tools/wctl2/docs/worktree-tests.md for isolated execution.

    git status --short --branch
    git rev-parse HEAD
    sha256sum wepp_runner/bin/wepp_forest_rs_261219{,_hill}
    wctl run-pytest tests/nodb/mods/test_omni*.py tests/rq/test_omni_rq.py tests/microservices/test_rq_engine_omni_routes.py tests/weppcloud/test_omni_report_templates.py tests/wepp_runner/test_forest_runner.py --maxfail=1
    wctl check-rq-graph
    wctl run-pytest tests --maxfail=1

Add direct and queued regressions under tests/nodb/mods/test_omni_forest.py and the relevant suites above. Show failure before each repair and passing cases after it. Update wepppy/rq/job-dependencies-catalog.md for changed queue edges. Run wctl run-npm lint and wctl run-npm test for frontend changes, applicable stub checks, changed-exception enforcement and wctl doc-lint on changed documents. Report skips and baseline failures separately.

## Validation and Acceptance

Retain request, persisted selection, clone paths, staged control and input identities, process arguments, source and routed inventories, job tree and displayed values. Prove the same selected IDs reach both merged landuse and routing. Test wrong ID, incompatible calendar or daily/hourly history, stale source, missing pass, forged path, concurrent replacement, switched engine and unauthorized request. Require explicit errors, unchanged sources, no false completion and a usable correction path. Repeat with both cleanup settings, direct and queued, plus a working Fortran control. A CLI-only pass or green job tree cannot establish application support.

## Idempotence and Recovery

Use disposable copies and the existing locked reset and retry path. Validate ownership before removing any previous child files. Preserve source generations, retained evidence and unrelated siblings. On failure leave the affected result visibly incomplete, correct the source or option and retry only the affected selection. No blanket cleanup, automatic conversion, silent fallback or rewriting saved engines. Withhold unverified combinations. Deployment is separate.

## Interfaces and Dependencies

Use existing WEPP Exec selection, Omni locks, NoDb, RQ and the verified paired CLI. The public entry points remain unchanged. A scenario calls hillslopes then watershed with its own published generation. A contrast calls watershed with selected whole passes and owns only its routed publication. Forest owns the numerical model. WEPPpy owns selection, authorization, process supervision and evidence of completion.

## Artifacts and Notes

Keep commands and compact results under artifacts, link them from the tracker and omit credentials and private run data. Record application, binary and review revisions separately.

Revision 2026-12-19 05:59 UTC. Initial plan scoped from the landed integration and mixed-pass experiment.

Revision 2026-12-19 06:07 UTC. Operator directed implementation and live testing. Incorporated the four reviews in the [checkpoint](../../artifacts/20261219_contract_decision.md#independent-review-dispositions). Preserve mandatory agriculture reruns when testing reuse.

Revision 2026-12-19 UTC. Added M6 at the operator’s request after upstream publication of 1.2.2.

Revision 2026-12-19 UTC, M4 archive follow-up. The operator requested repair of the November archive regression. Use canonical ZIP link entries verified against the exact source/destination relationships emitted by Omni. Include ordinary Fortran contrast deck links. Restore the parent payload and recreate the links last. Compare hashes, reports and unchanged dispatch on a completed disposable project. Forest receipts contain local inode identities, so preserve their meaning only for verified archived files when translating identities on restore. Keep unrelated and stale receipts ineligible. Check the private archive, retention and old ZIP paths alongside the new round trip.
