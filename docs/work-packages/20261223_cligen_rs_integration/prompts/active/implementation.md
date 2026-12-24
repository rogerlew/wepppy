# Qualify a config-only CLIGEN generator in WEPPpy


This living ExecPlan follows `docs/prompt_templates/codex_exec_plans.md`.
Keep progress, findings, decisions and outcomes current with the tracker.


## Purpose / Big Picture


Let an authorized author choose a climate generator at project creation.
A normal user continues using Climate Options and Run WEPP unchanged.
Prove the choice through the bytes actually consumed by WEPP. The current
stage is scaffold/surrogate discovery only. The successor is the wired pilot
below. Adapter implementation alone cannot close it.


## Progress


- [x] 2026-12-24 04:30 UTC. Isolated WEPPpy master and dispatched config, runtime and release reviews.
- [x] 2026-12-24 04:32 UTC. Compared the two Linux executables on ten paired cases.
- [x] 2026-12-24 04:38 UTC. Mapped launchers, bypasses, consumers, controls and proposed contract changes. Withheld public preset registration.
- [x] 2026-12-24 04:40 UTC. Replayed all ten comparisons from the documented probe and checked scaffold links.
- [ ] Record operator decisions, update canonical contracts and commit independent reviews as the checkpoint.
- [ ] Implement and test release admission and the adapter in isolation.
- [ ] Wire project creation, job execution and safe publication for the approved cases.
- [ ] Verify a complete pilot through WEPP, browser, archive and recovery. Review before any broader activation.


## Surprises & Discoveries


The current WEPPpy generator advances the K10 storm timing random stream
on positive burns. Rust 6.0.0 advances K1 through K9. At burn 17 the same
station inputs produced 2,292 changed continuous lines and 690 changed
observed lines. Some blank seed paths burn 12345. Legacy command flags
also appear in file headers. A literal header echo is distinct from proof
of actual execution.

Generic config getters collapse malformed values into defaults, project
updates can add missing keys and ordinary creation lists named presets.
Some builds clear prior files before validating the requested mode. Queued
jobs replay client input. Restricting a control in HTML cannot enforce
the selection boundary.


## Decision Log


2026-12-24 04:30 UTC, operator. Selection is config and Config Builder only,
independent of seed, station database, climate dataset and WEPP Exec.

2026-12-24 04:38 UTC, integrator recommendation. Freeze a release ID in
project-owned config. Restrict Builder selection to Admin/Root with current
human identity, preserving ordinary execution permissions. Avoid listing a
new preset. Begin with Linux x64 Vanilla Single, unchanged US 2015 donor,
no scaling and absent or zero burn. Reject incompatible generated requests
before mutation. These limits follow the measured differences and are
pending operator approval. No automatic upgrades or Fortran substitutions.


## Outcomes & Retrospective


The standalone comparison identifies a safe candidate for further tests.
It cannot certify integration. The project lifecycle, real worker, published
climate, model output, performance and rollback evidence are outstanding.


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
contracts with implementation pending. Define who may select versus execute,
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

Use `cligen_runspec: 1`, `station.par`, `mode: continuous`, first year 1,
requested years, interpolation `none`, `faithful_5_32_3`, faithful QC,
`overwrite: false` and quality on. Use generated relative basenames only.
Set `rng.burn` to 0 for explicit zero and omit it on automatic Vanilla.
For byte tests align `output.command_echo` to the prepared legacy argument
order. Never use it to infer which executable ran. Validate all three
products and their matching identifiers and hashes. Prove repeatability
and correct refusal with real binaries before exposing selection.


### 3. Wire the project and build


Add one optional typed `cligen_binary` to `wepppy/nodb/config_builder/schema.py`,
`snapshot.py`, `registry.py` and `resolver.py` in that directory. Include
the inventory in revision checks. Update `wepppy/microservices/rq_engine/builder_routes.py`,
`wepppy/weppcloud/templates/config_builder.htm` and
`wepppy/weppcloud/controllers_js/config_builder.js`. Only authorized authors
receive the selector and can validate or create a selected project. Preview
the exact release. Require a flattened `config.cfg` and matching
`config-manifest.json` at creation. Legacy omission must leave old snapshots
and fingerprints usable. Preserve frozen selection through reader, update,
clone, batch, parent and restore paths in the inventory.

Reject alternate selectors before mutation in creation routes, Climate
requests and queue replay. In `wepppy/nodb/core/climate.py` and
`climate_build_router.py` resolve identity from project authority before
clearing anything. Check the effective mode and seed on parsed input before
persisting it. Compare at worker admission and finalization to detect stale
requests. Keep direct legacy calls unchanged. Route only admitted Vanilla
through the adapter. Preserve station selection, climate directory locks and
existing supersession rules.

Use visible attempt directories under `climate/` as for Daymet. Retain
input, log, failed/partial products and status. Prepare a separate flat
publish set using `wepppy/nodb/_derived_build.py`. Publish the accepted
text, references and monthlies with rollback. Keep the previous successful
climate until commit. Ensure retries and switching modes cannot delete
evidence or select a raw stale file. Record active and raw digests. Verify
report freshness and WEPP preparation without teaching them a new format.


### 4. Qualify the wired pilot


Use private disposable projects with a real browser, admitted RQ worker and
the actual Linux release. Verify the old default and pilot side by side,
including a rejected positive seed, forbidden field injection, incomplete
products, concurrent edits and a stale deployment. Run WEPP and compare
the resulting reports, inputs and timestamps. Observe time, peak memory and
disk use against equivalent legacy projects. Verify visible diagnostics,
project download and archive restore under normal authorization. Obtain
independent correctness and security reviews and close every medium/high
finding. Record environment and permissions. Treat deployment separately.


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


The old project must reproduce its baseline. On the same station the
new permitted project must yield matching daily fields and a reviewed
header, matching receipt and report source, and the exact intended input
under `wepp/runs/`. A rejected change cannot lose the prior successful
result or block the project page. Reopen a restored project on a reader
without the release and prove retained results remain available.
Production-equivalent worker, group, mount and permission evidence is
required before rollout. Keep observed PRN, positive burns, other station
catalogs, modified stations, multi-location and mapped v2 off this path
until each has a reviewed contract and end-to-end proof.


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


Proposed `resolve_cligen_binary` takes a raw config option with a distinct
absence sentinel and returns a validated release ID. Installation owns the
mapping from ID to immutable executable and metadata. A worker derives a
frozen build identity from that mapping. The Rust adapter consumes that
identity, attempt directory, station basename, years and optional seed and
returns relative product names and verified hashes. No path or free-form
arguments cross the request boundary. Preserve the existing Python
`Cligen.run_multiple_year` filename return and observed Boolean contract.

Revision 2026-12-24 UTC. Scaffolded after independent reviews and a direct
comparison. Limited the pilot because seed behavior and preset discovery
differ from the initial assumptions.
