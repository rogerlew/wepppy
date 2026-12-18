# Run WEPP-Forest Rust through WEPP NoDb

## Purpose / Big Picture

A modeler should be able to choose a qualified Rust executable, reopen the project, run a continuous hillslope and watershed simulation and inspect the usual water and sediment reports. A successful result should identify the exact executable and inputs that produced it. Existing Fortran projects must keep working. This living plan follows `docs/prompt_templates/codex_exec_plans.md`. Maintain the four living sections and [tracker](../../tracker.md) together.

## Progress

- [x] 2026-12-18 00:43 UTC — Confirmed the operator requested the scaffold and readiness findings only.
- [x] 2026-12-18 00:47 UTC — Replayed the connected storm and isolated packaged and source reader behavior. Retained [reproduction steps and results](../../artifacts/readiness.md).
- [x] 2026-12-18 00:51 UTC — Repeated the documented probe on fresh output and confirmed the same pass digest and consumer results.
- [ ] 1. Obtain the supported mode and release decisions. Complete the reviewed contract checkpoint.
- [ ] 2. Qualify the paired native consumers against original Forest artifacts.
- [ ] 3. Implement and test preparation and execution on an isolated candidate.
- [ ] 4. Wire NoDb, job finalization, reports and compatible selection.
- [ ] 5. Qualify the real workflow and close independent reviews.

## Surprises & Discoveries

Forest 1.2.0 emits native Parquet and a binary hillslope pass (HBP) for each routing input. The shipped wepppyo3 Python extension rejects hourly HBP 2.2. A scratch build from main decodes it for daily reporting. Both fail to read native Parquet metadata for water balance and TotalWatSed3, the daily combined water and sediment report. A reader upgrade needs tests for both formats. A successful startup preflight proves import, API and artifact identity only.

## Decision Log

On 2026-12-18 00:43 UTC the operator limited this turn to the scaffold and readiness. On 2026-12-18 00:47 UTC Codex selected the tagged 1.2.0 connected storm as a reproducible initial control. The older sibling tree and the development extension have local edits. The release for eventual use, supported modes and implementation remain undecided.

## Outcomes & Retrospective

The CLI connected a fresh pass to a watershed and wrote 20 tables. The development build passed 23 filtered Rust tests and seven native Python writer tests. The original outputs exposed a separate reader failure. No production behavior changed. This scaffold cannot count as implemented or wired. Resume at milestone 1 when implementation is authorized.

## Context and orientation

From the WEPPpy root, read `wepppy/nodb/AGENTS.md`, `wepp_runner/AGENTS.md` and `tests/AGENTS.md`. NoDb persists project settings in files. `wepppy/nodb/core/wepp.py` exposes `Wepp.wepp_bin`, `pass_family`, preparation and execution. `wepp_prep_service.py` and `wepp_run_service.py` in the same directory orchestrate files and processes. `wepp_runner/wepp_runner.py` discovers installed binaries, makes positional controls and launches them. `wepp_runner/wepp_binary_capabilities.py` validates paired metadata. RQ is the background job queue. Its postprocessing stages in `wepppy/rq/wepp_rq_stage_post.py` currently expect source files for conversion.

Forest v1 run controls are TOML files with named fields. Forest reads paths relative to each control. The command-line output directory is relative to the working directory. A single batch produces combined hillslope tables. The watershed consumes individual HBP files and adds its tables to the same directory. Existing files can cause refusal. Interchange 1.2 describes the report format, independently of the run control and HBP versions.

## Plan of work

### 1. Agree on the contract before implementation

Start from the readiness identities and record the actual base. Use `docs/standards/contract-first-change-standard.md`. Create a dated `artifacts/<date>_contract_decision.md` with the exact change, alternatives, operator approval, valid states and tests. Reconcile `docs/schemas/wepp-executable-selection-contract.md`, `docs/ui-docs/contracts/wepp-exec-version-selection-contract.md`, `docs/schemas/wepp-run-input-contract.md` and applicable project-owned config, soil, pass, WQ, output scope, persistence and RQ contracts. Define direct dataset ownership, calendar mapping, invalidation, no-prep and rerun semantics. Compare the mode list in [the package](../../package.md) against both roles and downstream consumers. State how to correct an unsupported choice without blocking page load.

Resolve Rust provenance explicitly. `docs/binary-lifecycle.md` and `wepp_runner/AGENTS.md` describe Fortran builds and source authority. The released pair identifies a Rust build branch merged into main. Record accepted source and equivalent verification requirements before vendoring. Keep both binaries outside discovery until qualified. Obtain two independent read-only contract reviews, disposition findings, amend the canonical documents with conformance pending and commit a standalone checkpoint. Record its SHA in the tracker. Verify it precedes implementation with `git merge-base --is-ancestor <checkpoint> HEAD`.

### 2. Establish an interoperable native pair

Repeat the readiness commands in an empty directory. Reduce the Parquet metadata failure to an original writer file and native consumer. Compare Forest `src/interchange/mod.rs` and wepppyo3 `wepp_interchange` metadata handling. Qualify the smallest compatible producer or reader correction. Require both water balance and TotalWatSed3 to consume untouched output. Include daily and hourly HBP coverage where consumed, malformed intervals, common-year padding and legacy pass regressions. Preserve the weighted routing rejection until a separately qualified combiner preserves interval data.

Verify the actual packaged CPython 3.12 library in a fresh process. Align the WEPPpy Dockerfile pins, preflight SHA and release evidence when refreshing it. Run `python docker/wepppyo3-interchange-preflight.py` in the intended runtime and verify module origins. Require the same file and API to pass the connected example. Do not introduce Python rewrites or a silent text fallback.

### 3. Prepare exact controls and execute the selected pair

Extend paired validation while preserving the existing boolean capability API. Validate names, roles, release identity, hashes and matching `features.run_file_format`, `run_file_version` and `run_file_schemas`. For TOML require integer 1 and exact `wepp-forest-hillslope-runfile-v1` and `wepp-forest-watershed-runfile-v1` declarations. Preserve positional operation when both lack run-file declarations. Reject partial, mismatched and unknown declarations. Include effective capabilities in selection freshness. Use installed IDs only.

Follow `make_hillslope_runs` in the prep service and `Wepp._make_watershed_run`. Generate controls from the same prepared inputs. Check years, hill IDs, water balance, climate, management, slope, soil, optional parameter files, channel geometry, structure and requested reports. Read back TOML with `tomllib`. Resolve `inputs.soil` relative to the control for `_validate_run_soil_capacity`. Check the actual selected capacity and preserve the current soil validation. Match every `outputs.pass` to exactly one correct `inputs.hillslopes_block` entry by ID.

In the run service and runner, use argument vectors matching the interfaces below. Preserve process supervision, cancellation, logging, resource bounds and failure reporting. Test a two-hill batch because the current per-hill loop would contend for combined output names. Use a fresh run-owned destination per attempt. Verify pass inventory and dates before routing. Prove a failed or repeated run cannot publish mixed generations. Validate isolated CLI versus prepared inputs before enabling discovery.

### 4. Wire the result into the normal workflow

Handle direct tables in both `WeppRunService` and `wepppy/rq/wepp_rq_stage_post.py`. Trace `_build_hillslope_interchange_rq`, `_post_watershed_interchange_rq`, `_build_totalwatsed3_rq` and `_run_hillslope_watbal_rq`. Bypass obsolete text waits and conversions only for validated direct output. Audit `wepppy/rq/interchange_rq.py` migration separately. Keep derived products, documentation, catalog refresh, cleanup, report readiness and errors consistent. Protect passes until routing completes. Verify `delete_after_interchange` and partial retries. Preserve the existing queue graph where possible.

Exercise Builder, existing project, schema freshness, admission before mutation, lock and reload, normal runs and checked-out no-prep runs. Verify selection, real page recovery, access checks and error messages before making the qualified pair discoverable. Update affected user, operator and developer documentation and the NoDb playbook.

### 5. Verify and review

Run the commands below and retain a real project replay under production-equivalent worker identity, groups, mounts, umask, configuration and orchestration. Trace one successful run and a failure followed by retry. Complete both dated review artifacts with independent reviewers. Resolve medium and high findings. Record implementation, wiring, local validation, environment validation and deployment separately.

## Concrete steps

Run from a task worktree whose source is consumed by the test runtime. Begin with the [scratch probe](../../artifacts/readiness.md#repeat-the-local-probes). Add focused coverage beside the named tests and exercise the new test files explicitly.

    wctl run-pytest tests/wepp_runner/test_binary_capabilities.py tests/nodb/test_wepp_binary_policy.py tests/nodb/test_wepp_prep_service.py tests/nodb/test_wepp_run_service.py tests/nodb/test_wepp_has_run_interchange.py --maxfail=1
    wctl run-pytest tests/wepp_runner tests/wepp/interchange tests/rq --maxfail=1
    wctl run-pytest tests --maxfail=1

Expect the new regressions to demonstrate the failure before correction and pass with the selected pair. Include the actual rendered page test for affected controls. Run frontend lint and tests if changed. If job edges change, update `wepppy/rq/job-dependencies-catalog.md`, run `wctl check-rq-graph` and check a live job tree.

## Interfaces and dependencies

Launch the two roles in this order.

    <hill-role> hillslopes <output-dir> <p1.run.toml> [<p2.run.toml> ...]
    <watershed-role> watershed <pw0.run.toml> <output-dir>

Use the approved paired binaries, existing wepppyo3 extension and existing `Wepp.run_hillslopes` and `Wepp.run_watershed` entry points. Keep selection durable via `wepp_bin`. Keep scientific routing in Forest and native report processing in wepppyo3.

## Validation and acceptance

Capture the request, reloaded state, prepared `wepp/runs` files, process arguments and fresh `wepp/output` artifacts. Compare the same inputs against direct execution using declared units and pre-agreed tolerances. Check calendar years against actual climate dates, ordered identifiers, runoff volume, sediment mass and outlet totals. The reference fixture produced 365 pass rows and day-one outlet sediment of about 6263.243 kg. Check eligible `H.peak.parquet` separately from existing peak fields. Inspect the catalog, TotalWatSed3, water balance and displayed watershed loss. Include a legacy control, stale artifacts, mismatched metadata, missing pass, failed model, unavailable optional output and unsupported input. Success requires verified reports and no false completion.

## Idempotence and recovery

Use disposable project copies. Preserve existing selections, prepared decks and historical results. Retry with a new clean attempt after any partial output. Reject mismatched passes and honor no-prep restrictions. Withhold new selection on failed qualification. Restore the previous matched release and extension through the existing release process if later authorized. Never rewrite saved project choices during rollback.

## Artifacts and notes

Store compact commands, hashes, comparisons and outstanding risks under `artifacts/`. Link them in the tracker. The initial [readiness record](../../artifacts/readiness.md) includes both success and failure controls.

Revision 2026-12-18 00:49 UTC — Initial plan reflects the scoped handoff and two independently reproduced native compatibility failures.
