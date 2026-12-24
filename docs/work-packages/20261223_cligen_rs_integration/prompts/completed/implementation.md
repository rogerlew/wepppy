# Qualify a config-only CLIGEN generator in WEPPpy


**Completed locally 2026-12-24 UTC.** Implementation `68957e003` and
[verification](../../artifacts/gates.md) cover the approved scope.
The broad gate passed. Separate deployment checks remain open.

This ExecPlan follows `docs/prompt_templates/codex_exec_plans.md`.
Keep progress, findings, decisions and outcomes current with the tracker.


## Purpose / Big Picture


Let every Config Builder creator choose a climate generator.
A normal user continues using Climate Options and Run WEPP unchanged.
Prove the choice through the bytes actually consumed by WEPP. Execution covers all active project
launchers, PRN replay and mapped Parquet with v2 output in the same delivery.
Adapter implementation or a single working mode alone cannot close it.


## Progress


- [x] 2026-12-24 04:30 UTC. Isolated WEPPpy master and dispatched config, runtime and release reviews.
- [x] 2026-12-24 04:32 UTC. Compared the two Linux executables on ten paired cases.
- [x] 2026-12-24 04:38 UTC. Mapped launchers, bypasses, consumers, controls and proposed contract changes. Withheld public preset registration.
- [x] 2026-12-24 04:40 UTC. Replayed all ten comparisons from the documented probe and checked scaffold links.
- [x] 2026-12-24 04:48 UTC. Rechecked field differences and the upstream K10 loop. Reviewed config update constraints and observed producers independently.
- [x] 2026-12-24 04:49 UTC. Replayed the A3 audit on released Linux bytes with the WEPPpy donor match.
- [x] 2026-12-24 04:52 UTC. Incorporated unrestricted Builder visibility, full coverage and both input routes.
- [x] 2026-12-24 04:54 UTC. Addressed final review of mapped calendars, EDDE overrides and selection visibility. Checked all 12 changed documents.
- [x] 2026-12-24 04:58 UTC. Operator pinned selection and approved remaining recommendations. Drafted canonical amendments.
- [x] 05:00 UTC. Both reviewers passed the amended contracts. Committed `6c206371a` before wiring.
- [x] 05:09 UTC. Verified offline import, release identity, negative installation cases and native invocation.
- [x] 05:19 UTC. Wired project creation, job admission, process workers and staged publication across active generators.
- [x] 05:25 UTC. Qualified PRN and mapped producers, v2 artifacts, spatial derivatives and failure recovery. Addressed independent review findings.
- [x] 05:31 UTC. Verified actual model preparation, hillslope execution, Chromium Builder, archive restoration and a disposable production-profile worker.
- [x] 06:28 UTC. Recorded the broad pass, separate baseline limitations and deployment conditions.


## Surprises & Discoveries


The current WEPPpy generator advances the K10 storm timing random stream
on positive burns. Rust 6.0.0 advances K1 through K9. At burn 17 the same
station inputs produced 2,292 changed continuous lines and 690 changed
observed lines. Automatic modified PRISM, E-OBS and AGDC burn 12345. Legacy command flags
also appear in file headers. A literal header echo is distinct from proof
of actual execution.

Generic config getters collapse malformed values into defaults, project
updates can add missing keys and ordinary creation lists named presets.
Some builds clear prior files before validating the requested mode. Queued
jobs replay client input. Restricting a control in HTML cannot enforce
the selection boundary. The current project config update contract
preserves saved selections. Even an additive backfill can change behavior.

The [mapped release audit](../../artifacts/mapped-probe.md) preserved 0.02 mm
in v2 where text showed 0.0 mm. The quality score describes text. Daily TD
and VP inputs produce RH endpoints. A matching scalar alone cannot validate
the humidity fields or storm history.


During integration, mixed CRLF and LF records in modified stations
required Rust-only line normalization. Sixteen Tenerife names required
ASCII display bytes while preserving fixed numeric columns. Both programs
refused 49 malformed catalog records. The archive test distinguished
Parquet footer metadata from the Arrow schema. A retired release did not
prevent reading an archived result. See [evidence](../../artifacts/verification.md).

## Decision Log


2026-12-24 04:30 UTC, operator. Selection is config and Config Builder only,
independent of seed, station database, climate dataset and WEPP Exec.

2026-12-24 UTC, operator. Any existing Builder creator may select CLIGEN.
Deliver comprehensive integration including `.prn` and `.parquet` with v2.
Document K10. This supersedes the original restricted scope.

2026-12-24 UTC, operator approval after review. Freeze the version
and observed policy when materializing a project. Create a new project to
switch. Preserve omission even during capability refresh. Use release-native
burn behavior with attribution. See the [approved decisions](../../package.md#approved-decisions)
and ADR-0190.


2026-12-24 UTC, implementation. Refuse Rust regeneration through
unmanaged parent links to preserve their original targets. Keep managed projection
mounts. Require the configured project limit for all continuous modes.
The published 6.0.0 quality validator can reject repeated equal wet
amounts. Retain the diagnostic and fail closed.

## Outcomes & Retrospective


See [local qualification](../../artifacts/verification.md), [browser](../../artifacts/browser.md)
and [worker evidence](../../artifacts/runtime-check.md). A disposable
Redis queue ran real admitted jobs. WEPP read the selected daily text.
No deployment, live supplier or production throughput result is implied.


## Context and Orientation


Start in the WEPPpy task worktree based on `origin/master`. The reference
revision is `cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`. The package is
`docs/work-packages/20261223_cligen_rs_integration/`. Its
[touchpoint map](../../artifacts/touchpoints.md) names the functions and
test boundaries. Refresh that inventory against the implementation base.
A project-owned config stores resolved values on disk. NoDb is WEPPpy's
persisted controller state. RQ is the queue that runs the build. CLIGEN
reads a station parameter file and produces daily climate text. WEPP
reads prepared copies of that text. Keep this interface intact.


## Plan of Work


### 1. Ratify the contract


Record decisions in [the checkpoint](../../artifacts/20261223_contract_decision.md).
Apply `docs/standards/contract-first-change-standard.md`. Amend the listed
contracts with implementation pending. Record existing creator access, selection lifetime,
omission, explicit IDs, failure responses, compatibility matrix and artifact
layout. Retain old clients and old results. Run two independent read-only
reviews of the actual amendments. Record dispositions, then commit the
checkpoint as a standalone ancestor. Verify it with
`git merge-base --is-ancestor "$CHECKPOINT" HEAD` before implementation.
No agent review substitutes for the operator's decisions.


### 2. Verify the release and implement the adapter


Keep the Fortran importer and strict `cligen532` verification intact.
Add `tools/vendor_cligen_rs_release.py` for offline intake of the approved
Linux ZIP and a fixed release entry in `wepppy/climates/cligen/`. Bind
the exact [pins](../../artifacts/20261223_security_review.md) before extraction.
Inspect regular members and bundled rights. Stage `cligen` and `cligen.json`
together with notices beneath a versioned installation, outside run control.
Check permissions on the deployed filesystem. Record release attribution,
dependency inventory, scan results and toolchain. The existing Fortran
adapter is the comparison baseline. No new service or package manager.

Add `wepppy/climates/cligen/rust_adapter.py`. Consume the exact staged
station bytes and a bounded year count. Serialize a fixed YAML document
using the existing PyYAML safe dumper, verify the release with its native
probe at install and run the absolute executable as `cligen run inp.yaml`
in an isolated attempt. Use `cligen validate inp.yaml` in qualification.
The run performs validation too. Preserve legacy timeouts unless measurements
justify change. Terminate and reap failed processes. Persist actual command,
return status, log, requested/effective burn and build identity.

For Vanilla use `cligen_runspec: 1`, `station.par`, `mode: continuous`, first year 1,
requested years, interpolation `none`, `faithful_5_32_3`, faithful QC,
`overwrite: false` and quality on. Use generated relative basenames only.
Resolve `rng.burn` from the actual caller. Preserve explicit zero, omit it
on automatic Vanilla and verify automatic 12345 through modified stations.
Test positive burns through 99999. Read [the K10 note](../../../../binary-lifecycle.md#cligen-seeds-and-storm-timing)
before interpreting differences.
For byte tests align `output.command_echo` to the prepared legacy argument
order. Never use it to infer which executable ran. Validate all three
products and their matching identifiers and hashes. Prove repeatability
and correct refusal with real binaries before exposing selection.


### 3. Wire the project and build


Add optional typed `cligen_binary` and `cligen_observed_input` to `wepppy/nodb/config_builder/schema.py`,
`snapshot.py`, `registry.py` and `resolver.py` in that directory. Include
the inventory in revision checks. Update `wepppy/microservices/rq_engine/builder_routes.py`,
`wepppy/weppcloud/templates/config_builder.htm` and
`wepppy/weppcloud/controllers_js/config_builder.js`. Give all Builder creators the same choices.
Retain standard validation and creation authorization. Preview the release, seed semantics
and dataset routes. Include both values in review and replay identity.
Require a flattened `config.cfg` and matching
`config-manifest.json` at creation. Legacy omission must leave old snapshots
and fingerprints usable. Preserve frozen selection through reader, update,
clone, batch, parent and restore paths in the inventory.

Reject alternate selectors before mutation in creation routes, Climate
requests and queue replay. In `wepppy/nodb/core/climate.py` and
`climate_build_router.py` resolve identity from project authority before
clearing anything. Check the effective mode and seed on parsed input before
persisting it. Compare at worker admission and finalization to detect stale
requests. Keep direct legacy calls unchanged.
Wire Vanilla and `par_mod`, including modified PRISM,
E-OBS and AGDC through serial and process-pool paths. Pass the same frozen
identity through observed, Future and EDDE calls. Remove implicit Fortran
selection from Rust branches. Exercise every route in the inventory.
Preserve station selection, climate directory locks and
existing supersession rules.

Use visible attempt directories under `climate/` as for Daymet. Retain
input, log, failed/partial products and status. Prepare a separate flat
publish set using `wepppy/nodb/_derived_build.py`. Publish the accepted
text, references and monthlies with rollback. Keep the previous successful
climate until its contractual commit point. Respect staged centroid
publication and unset hillslope mappings on later revision failure.
Ensure retries and switching modes cannot delete
evidence or select a raw stale file. Record active and raw digests. Verify
report freshness and WEPP preparation without teaching them a new format.


### 4. Deliver both observed routes


Use the [producer matrix and acceptance rules](../../artifacts/observed.md).
Compare the actual PRN bytes, adjusted station, legacy flags, observed
quality, timeouts, padding, replacements and year span across the existing
routes. Run the Rust adapter with `observed.prn` on PRN inputs. Exercise
EDDE's separate capture, strict supervision and generator digest.

Build single-file mapped inputs upstream of PRN conversion. Qualify GridMET,
Daymet and Prism800m point and spatial cases. Test masks and dates before
interpolating or joining. Emit explicit physical names, units, humidity,
calendar, source, location and paired outputs. Preserve `.cli.parquet` v2,
`.cli`, provenance and quality together. Use independent readback and negative
fixtures for version, header, daily weather, wet days, run IDs and hashes.

Verify raw, revised and scaled products separately. Trace every child to
its native cell or parent, including shared weather, wind, temperature,
dew point, radiation, monthly adjustments and any model-only transformations.
Compare resolved WEPP text and report lineage with the selected active
derivative. Do not substitute report Parquet for the generator's product.


### 5. Qualify the full integration


Use disposable projects with a real browser, admitted RQ worker and the
actual Linux release. Run legacy defaults and both Rust policies. Exercise
ordinary creators, older clients, unsupported combinations, forbidden
overrides, incomplete products, concurrent edits and stale jobs. Exercise
catalogs, seeds, spatial modes, scaling, changes of dataset and imported
files. Verify refresh, fork, batch, clone, download, restore and recovery.

Run WEPP and inspect reports, consumed inputs and timestamps. Measure time,
peak memory and disk use against equivalent legacy projects. Verify visible
diagnostics under normal authorization. Obtain independent correctness
and security reviews and close every medium/high finding. Record environment
and permissions. Treat deployment separately.


## Concrete Steps


From the candidate worktree, start with the [reproducer](../../artifacts/comparison.md).
Check the installed preset and isolated test prerequisites. Run the following
focused commands during implementation.

    git status --short --branch
    wctl run-pytest --preflight-only -- tests
    wctl run-pytest -- tests/climate/test_cligen_binary_provenance*.py tests/climate/test_cligen_run_observed_retries.py tests/nodb/test_climate*.py tests/nodb/test_build_climate_race_conditions.py
    wctl run-pytest -- tests/nodb/test_project_config*.py tests/microservices/test_rq_engine_{builder,project,project_config_update,climate,setup_discovery}_routes.py tests/weppcloud/routes/test_config_builder_ui.py
    wctl run-pytest -- tests/rq/test_climate_{attempt,rehydration}.py tests/rq/test_batch_rq_retry_selection.py tests/nodb/test_wepp_prep_service.py tests/docker/unit/test_project_config_rollout_contract.py
    wctl run-npm lint
    wctl run-npm test
    wctl run-pytest -- tests --maxfail=1

Add positive and negative cases to these suites before wiring. Include full
affected domains per `tests/README.md` before the sampled broad run. Expect
new cases to fail first at the intended boundary and pass after wiring.
Run `wctl run-stubtest wepppy.nodb.core.climate` and `wctl check-test-stubs`
for interface edits. On queue wiring changes update the job dependency
catalog, run `wctl check-rq-graph` and inspect a live job tree.
Run `wctl doc-lint --path FILE` for each edited document and
`git diff --check`. Record actual counts, failures and environment gaps.


## Validation and Acceptance


Old projects must reproduce their baseline. Require exact prepared inputs
and repeated output for a frozen release. Compare aligned continuous and
PRN controls at omission and zero. Explain every positive-burn difference
by field, including downstream consequences. Record scientific decisions
before accepting differences. Exercise both routes on matched source days,
then account for PRN rounding, missingness, humidity, wet days and revisions
independently. A complete acceptance table must link each active route to
its job, raw products, final files, report receipt and actual model run.

A rejected change cannot lose prior committed results or block the project
page. Reopen a restored project on a reader without the release and prove
retained results remain available. Production-equivalent worker, mount and
permission evidence is required before rollout.


## Idempotence and Recovery


Use one new attempt per retry. Test crashes before and during publication,
rollback without deleting evidence, and superseded output rejection.
If a release is withdrawn, stop new selections, preserve existing project
pins and results, and fail only dependent builds. Restore the approved pair
and compatible application together. Do not roll back to readers that
ignore an explicit Rust choice. Never repoint an ID or reclassify history.


## Artifacts and Notes


Store sanitized logs, checksums, commands and review dispositions under
the package's `artifacts/`. Reference private project records by approved
opaque identifiers. The [tracker](../../tracker.md) distinguishes local
implementation, integration, validation and deployment.


## Interfaces and Dependencies


`project_selection` reads explicit, validated options from project-owned
config. An absent option remains absent. Installation owns the
mapping from ID to immutable executable and metadata. A worker derives a
frozen build identity from that mapping. The Rust adapter consumes that
identity, attempt directory, station basename, years, resolved seed and
optional observed input descriptor (PRN or mapped with fixed bindings).
It returns relative product names and verified hashes. No path or free-form
arguments cross the request boundary. Preserve the existing Python
`Cligen.run_multiple_year` filename return and observed Boolean contract.

Revision 2026-12-24 UTC. Scaffolded after independent reviews and a direct
comparison.

Revision 2026-12-24 04:52 UTC. Expanded the first delivery per operator
direction. Added producer-specific acceptance, field-level seed evidence
and immutable selection recommendation after independent review.
