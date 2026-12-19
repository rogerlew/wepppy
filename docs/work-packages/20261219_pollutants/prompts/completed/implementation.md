# Connect the released hillslope pollutant model to WEPPcloud

**Completed locally 19 December 2026 UTC.** See the [validation record](../../artifacts/20261219_validation.md) and [user guide](../../../../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-pollutants.md).

Maintain this plan and [tracker](../../tracker.md) together under [the ExecPlan guide](../../../../prompt_templates/codex_exec_plans.md). All dates are UTC.

## Purpose / Big Picture

Let a modeler select example constituents or enter site measurements in WEPP Advanced Options. After an hourly watershed run, show the hillslope contribution at the outlet, where it came from and which channel beds gained hillslope sediment. Preserve existing runs and saved legacy inputs. Use the solver and reader already shipped in WEPPpy.

## Progress

- [x] 2026-12-19 18:03 UTC. Traced binary selection, legacy phosphorus, Bootstrap, publication and reporting.
- [x] 2026-12-19 18:07 UTC. Exercised the [offline builder](../../artifacts/control.html) in Chromium, ran its output through the installed pair and checked a disposable Git hook.
- [x] 2026-12-19 18:10 UTC. Checked the two-year reference table including leap day against annual channel exports.
- [x] 2026-12-19 18:32 UTC. Replaced the initial mockup with the Advanced Options macros and Omni row pattern. Exercised 19 constituents over one and two years.
- [x] 2026-12-19 18:42 UTC. Recorded [independent planning reviews](../../artifacts/20261219_review.md), reproduced singleton collapse and unchanged native receipts on spatial edits, and extended the offline checks.
- [x] 2026-12-19 19:10 UTC. The operator included Omni scenarios and contrasts under one global pollutant configuration. [Native contrast replay](../../artifacts/evidence.md#mixed-source-contrast-replay) matched the full reference.
- [x] 2026-12-19 19:13 UTC. D3 retains independent tracer examples and clarifies the scope of the model. Verified the original results after adding 17 tracers.
- [x] 2026-12-19 19:15 UTC. The operator approved D2 and D4. All four product decisions are settled.
- [x] 2026-12-19 19:22 UTC. Prepare the example parameterization ADR and update [security triage](../../artifacts/20261219_security_review.md).
- [x] 2026-12-19 19:23 UTC. Approve and promote the [proposed behavior](../../artifacts/20261219_contract_decision.md) through the contract checkpoint. Standalone ancestor `5f78e070233368220cd26e14c178b8a491a20f16`.
- [x] 2026-12-19 19:39 UTC. Wire executable selection and editable, independently enabled lists.
- [x] 2026-12-19 19:59 UTC. Prepare hillslope files, qualify Bootstrap edits, verify admission, reuse, cleanup and publication.
- [x] 2026-12-19 19:52 UTC. Implement the outlet report, then the map layers. Exercise actual generated files through both.
- [x] 2026-12-19 19:59 UTC. Write Usersum documentation last, review correctness and security, and verify the full workflow on a disposable project.

## Surprises & Discoveries

The verified executables already advertise the model, but `wepp_runner/wepp_binary_capabilities.py` exposes only two Boolean selection fields. A UI built on the current return value alone will never offer the new feature. The [probe](../../artifacts/check_preview.py) reproduces this gap.

The existing Bootstrap hook protects `.run.toml` and permits a separate text file. It does not interpret pollutant TOML. The runner explicitly expects pass minor 2 for all hourly hills and has fixed table sets. The native solver itself already produced the expected three tables.

One row loses its list shape under ordinary request normalization. A coefficient-only edit can change delivery without changing the hydrologic reporting receipt. The [two-hill replay](../../artifacts/evidence.md#two-hill-replay) demonstrates why both the admission identity and the application publication identity matter.

The EBE table includes selected gauges. Its unique ID count cannot identify the terminal reach. Follow Forest's channel enumeration in `loss_pw0.chn.parquet`. A three-gauge native run verifies the outlet. Historical checkouts use their physical labels when the main preparation record is inapplicable. Byte-equivalent restores retain valid geometry. Retiring routed files invalidates their catalog entries even if the reroute fails.

## Decision Log

On 2026-12-19 the operator requested an opt-in model, an always editable list on capable executables, outlet daily delivery, annual maps and Bootstrap editing. The operator requested the existing Advanced Options patterns, unchanged WEPP Exec and WEPP UI controls, no file preview, theme support, a larger list, two plot modes and annual bed measures. The [catalog](../../artifacts/constituents.md) records 19 editable examples plus Custom. No site default has been selected.

Keep the left-aligned checkbox as the first field under Pollutants and use the Omni list actions. Reuse the current controls for executable and hourly settings. Handle the saved legacy values in NoDb even when v1 is off. Regenerate changed passes for now. Consider HBP mutation separately.

On 2026-12-19 Codex proposed one input file per hill. This keeps generated controls protected and supports concentration differences without a second spatial editor. A full regeneration can overwrite a spatial study, so distinguish project settings from a prepared checkout before applying them.

On 2026-12-19 the package author accepted the planning review findings as proposed requirements and tests. The [action matrix](../../artifacts/20261219_contract_decision.md#request-and-persistence-matrix) distinguishes full preparation, prepared execution and reuse. Do not infer operator approval from reviewer agreement.

On 19 December the operator approved the checkpoint, parallel implementation and local commits. For a confirmed switch to legacy, send the replacement fingerprint separately because the legacy request omits the entire v1 object. Keep that authorization out of saved settings.

## Outcomes & Retrospective

The completed implementation uses the shipped 261219 executables. The browser sends typed rows, NoDb records the list and the prepared files drive hillslope delivery. Independent checks covered the report, maps and scope changes. [QA](../../artifacts/20261219_qa_review.md), [correctness](../../artifacts/20261219_correctness_review.md) and [security](../../artifacts/20261219_security_review.md) document the local checks and the remaining environment boundary.

## Context and Orientation

Start at the repository root. Read [the brief](../../package.md) and [the proposed matrix](../../artifacts/20261219_contract_decision.md). A hillslope binary pass (HBP) carries water and sediment from a hillslope to the watershed. Version 2.3 stores the panel in the header. The panel has an ID, name and four concentrations for each constituent. NoDb stores project settings. RQ runs jobs. Bootstrap is the project's version-controlled prepared input tree. WEPP-WQ is a separate chemistry model.

## Plan of Work

### 1. Contract and control

Complete the contract-first checkpoint before editing production files. Obtain approval of the finite matrix, amend applicable owner contracts, get two independent read-only reviews, resolve findings and commit the checkpoint separately. Write failing tests for the real run-page include and event controller before wiring them.

In `wepp_runner/wepp_binary_capabilities.py` resolve the versioned declaration through verified matching roles. Keep the existing Boolean API typed. Populate the eligible per-binary mode in `wepppy/weppcloud/routes/run_0/run_0_bp.py` outside the conditional for WQ. Add the card next to `wepp_phosphorus_options` in `wepppy/weppcloud/templates/controls/wepp_pure.htm`. Use the existing Pure macros, delegated events, accessible labels and read-only behavior. Reuse the markup in [the prototype](../../artifacts/control.j2) inside the existing form. Keep ordinary theme styles and render user text safely.

In `wepppy/weppcloud/controllers_js/wepp.js` handle initialization and changes to `#wepp_bin` alongside `syncWqSupport`. Audit all seven form serializations. Centralize mode filtering for applicable actions and keep unrelated submissions clean. Hidden inputs can still submit. Preserve edits through toggles. Reload the last accepted full Run or Prep draft, including unfinished rows when disabled. Verify rejected submissions and no-prep runs leave saved drafts unchanged. Collect permitted JSON once before status reset. Preserve raw panel arrays in the route adapter and validate the proposed effective settings under the existing submission lease. Apply the separate configuration-only save exception. Confirm an ordinary run succeeds with a disabled incomplete draft, and that an enabled invalid list cannot mutate the saved run or enqueue work.

### 2. Prepared inputs and publication

Inspect `wepppy/nodb/core/wepp_input_parser.py`, `wepp_prep_service.py` and `forest.py` together. Distinguish omitted legacy values from explicit unsupported inputs at both admission and execution. Resolve the effective `run_wepp_ui` setting before writing. Skip legacy map setup and `_prep_phosphorus` for a v1 pair even when disabled in inline, RQ and staged preparation. Bind the proposed settings through prep-only dispatch and recheck the selected Bootstrap inputs before ref changes and cleanup. Retain the legacy project values for a switch back. Materialize a panel beside each protected run file after the existing optional inputs settle. Use the existing TOML writer and the native schema. Avoid string assembly in production.

In `wepp_runner/forest_controls.py`, add the reference only to the hillslope input set and bind the actual file to the input identities. In `wepppy/weppcloud/bootstrap/pre_receive.py` assess changed pollutant files through the approved input contract. Validate the entire selected set before execution. Recheck a changed checkout after enqueue. Preserve the ability to commit different valid concentrations without editing the run files. Reject stale passes before replacing a complete generation.

In `wepp_runner/wepp_rs_runner.py`, address `_published`, `Generation.check_inventory`, routed hashes and retirement. The hill table sits outside the `H.*.parquet` glob. In `wepppy/nodb/core/forest.py`, address existing generation load, cleanup and completion. Derive inventory from admitted input, preserve historical receipt reads, and update the report catalog only after successful publication. Include the executed panel and all product identities in the application receipt. Test enabled to disabled, failure to retry, renamed and edited panels, identical native receipts and watershed-only requests.

### 2a. Omni scenarios and contrasts

Follow the [Omni scope decision](../../artifacts/20261219_contract_decision.md#omni-scenarios-and-contrasts). In `omni_forest.py` use the same resolved project inputs across scenarios. Reuse the exact pass selection for the annual hill view. Verify contrast channel and outlet products and bind them to the source attempts. Test direct, sequential and pooled execution, spatial coefficients, retired sources, a changed coefficient with unchanged IDs, off runs and comparison scopes. Compare a mixed-source contrast with the corresponding full run.

### 3. Report and dashboard

Wire `wepppy/weppcloud/templates/controls/wepp_reports.htm` to an authorized report in `wepppy/weppcloud/routes/nodb_api/wepp_bp.py`. Reuse the focus, context and `d3.brushX` behavior of `wepppy/weppcloud/templates/reports/wepp/daily_streamflow_graph.htm`. Offer only delivery and concentration modes. Keep the full-period table independent of zoom. Compare each displayed total to unrounded outlet rows before formatting.

Use `wepppy/weppcloud/static/js/gl-dashboard/ui/wepp-statistic.js`, `ui/water-quality.js` and `data/water-quality.js` as patterns. Read annual pollutant rows directly. Do not aggregate them again as daily WQ. Test two hills and two reaches, multiple constituents, a dry year, leap day, storage release, a constant series and signed changes. Check units, missing-data behavior and correctly keyed geometries.

### 4. User guidance and release evidence

After successful real runs, update `wepppy/weppcloud/routes/usersum/weppcloud/models/wepp/ENDUSER.md` and `wepp-run-results.md` in the Usersum tree. Include [when to use WEPP-WQ for N and P](../../package.md#choosing-between-pollutants-and-wepp-wq). Explain that this reduced-order tracer model does not simulate biogeochemistry. Distinguish a single tracer’s water and sediment components from overlapping estimates for separate tracers. Document fixed coefficients, analyte mass basis, dry sediment, lateral plus tile drainage, zero values, examples and calibration. Explain why hillslope export may exceed outlet delivery, how storage changes over time, and why model output omits channel sources. Show the form, Bootstrap workflow and recovery, filenames, daily report and map controls using the verified screens. Check help links, user roles and practical readability.

## Concrete Steps

From the WEPPpy root run the [preview exercise](../../artifacts/evidence.md). For production milestones start with the following suites and add dedicated tests for the behavior above.

    wctl run-pytest tests/wepp_runner/test_binary_capabilities.py tests/wepp_runner/test_forest_runner.py tests/weppcloud/routes/test_pure_controls_render.py tests/weppcloud/bootstrap/test_pre_receive.py
    wctl run-npm lint
    wctl run-npm test
    wctl doc-lint --path docs/work-packages/20261219_pollutants

## Validation and Acceptance

Check the actual UI and saved values across selections, incompatible settings and two users with different privileges. Exercise cancellation and confirmation of spatial replacement with pollutants enabled and disabled. Change the checkout after confirmation and verify stale authorization cannot overwrite new values. Test uncommitted edits independently. Run a connected example twice in separate output directories. Ordinary hourly input produces 2.2 and no pollutant files. Configured hourly input produces 2.3, exactly one annual row per hill or channel per constituent per year, and one outlet row per calendar day per constituent. Test daily 2.0 separately. Confirm no duplicate discharge or bed mass on a multi-constituent map. Test an edited two-hill checkout through an actual worker and reproduce the final report from the archived output.

## Idempotence and Recovery

Use fresh disposable projects. Keep originals, commit IDs and receipts. On invalid input show the affected hill, constituent and field. Do not change the accepted run. After a failed simulation withhold partial products and rerun the complete affected selection. Restore the recorded Bootstrap checkout to undo spatial edits. Never route an old pass as if it included a new concentration.

## Artifacts and Notes

[Evidence](../../artifacts/evidence.md) records the public deck, unrounded comparison and limitations. Update the tracker at each milestone. Keep confidential inputs and project paths out of the record.

## Interfaces and Dependencies

Use the existing WEPP selection provider, lifecycle locks, per-project NoDb, TOML, Bootstrap, Parquet readers and current dashboard query access. The [matrix](../../artifacts/20261219_contract_decision.md) names the routes, fields, inputs, units and failure expectations. No additional service or queue is proposed.

Revision 1 on 2026-12-19 records planning and prototype evidence before any production checkpoint.

Revision 2 on 2026-12-19 records the operator’s UI corrections, expanded examples, report choices and rerun policy.

Revision 3 on 2026-12-19 records review dispositions and separates offline evidence from production acceptance.

Revision 4 on 2026-12-19 includes global pollutant settings for Omni scenarios and contrasts and records the mixed-source replay.

Revision 5 records local implementation, corrections from independent review and the validation boundary.
