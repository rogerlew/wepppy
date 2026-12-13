# Simplify project preparation workers

Completed locally 2026-12-13 23:51 UTC. The three workers are shorter and retain the original signatures. All 180 focused cases passed. The [validation record](../../artifacts/validation.md) explains the unrelated broad-suite failure and local test environment.

## Purpose and context

The Redis Queue (RQ) module `wepppy/rq/project_rq.py` runs an inline project smoke test, serializes same-run watershed mutations, and reports channel conditioning. Maintainers should be able to follow each stage and transaction without changing what queued jobs execute or clients observe.

## Progress

- [x] 2026-12-13 23:42 UTC — Measure current workers and inspect contracts and callers.
- [x] 2026-12-13 23:45 UTC — All 140 focused cases passed before production edits.
- [x] 2026-12-13 23:48 UTC — Extracted the three stages, predecessor selection and diagnostic transport. All 180 focused cases passed.
- [x] 2026-12-13 23:51 UTC — Checked outputs, quality and repository gates. Archived the plan with the outstanding climate result.

## Surprises & Discoveries

The inline worker defines a local task switch that always returns true. Only RedisPrep timestamps actually select the remaining work. The channel lock helper already returns its callback result.

## Decision Log

2026-12-13 23:42 UTC — Codex will keep the copy guard, enqueue sites and worker dispatch names fixed. Existing jobs rely on fully qualified names. The RQ response contract and WBT conditioning diagnostics schema in `docs/schemas/` govern completion and controlled failures. No behavior change is intended.

2026-12-13 23:51 UTC — Codex removed the always-enabled stub, retaining the original initialization status messages. Private callbacks keep each controller action inside its existing lock. The two touched exception logs name the operation instead of a stale source line. An existing best-effort lock cleanup path now logs a warning on RuntimeError and continues as before.

## Milestones and plan of work

First extend `tests/rq/test_project_rq_mutation_guards.py` to observe the inline run and decode the exact diagnostic trigger. Verify against the original code. Exercise absent and populated timestamps, optional RAP data, WBT and legacy non-diagnostic workers, valid and missing required diagnostics. Preserve the existing failure for malformed state. Admission tests cover missing, stale, active, orphaned and conflicting prior jobs independently of actor policy.

Then split `test_run_rq` into private preparation and execution steps. Isolate the watched predecessor walk in `_enqueue_serial_subcatchment_tree` while preserving the watch order, retries, and transaction. Return channel diagnostics from the locked mutation and isolate the reduced metadata and transport in `build_channels_rq`. Keep controlled errors distinct from unexpected failures.

Finally repeat worker and integration tests. Compare Lizard reports, signatures and generated queue dependencies with the base. Update `wepppy/rq/README.md` and record the evidence in the package.

## Concrete steps and validation

From the task worktree root, use the installed dev preset and isolated test container.

    wctl run-pytest --profile python -- tests/rq/test_project_rq_mutation_guards.py tests/rq/test_wbt_controlled_failure_integration.py tests/rq/test_vector_fork_retention.py::test_developer_test_run_replaces_and_accounts_before_pipeline tests/rq/test_job_info.py tests/nodb/test_channel_boundary.py -q -rs
    /workdir/wepppy/.venv/bin/lizard wepppy/rq/project_rq.py
    python3 tools/check_broad_exceptions.py --enforce-changed --base-ref 861b2a421
    wctl run-pytest --runtime-root /home/workdir/hangman-browser-runtime --shape-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/shape_parser_cli --geoparquet-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/geoparquet_parser_cli --preflight-only -- tests
    wctl run-pytest --runtime-root /home/workdir/hangman-browser-runtime --shape-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/shape_parser_cli --geoparquet-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/geoparquet_parser_cli -- tests --maxfail=1

Require passing focused cases, matching channel metadata and decoded trigger, no completion on missing diagnostics, and persisted job IDs and links reused on retry. Inspect skips. Record broad failures and determine whether they concern changed code. Use `wctl doc-lint --path` for each changed document.

## Interfaces, dependencies and recovery

Keep all signatures in `wepppy/rq/project_rq.pyi` unchanged. The lock helper returns the callback result. Redis pipelines remain scoped to one attempt. Use disposable fixture directories and unique test queue keys. Tests can be repeated. Revert the task implementation commit to recover, with no migration.

## Outcomes & Retrospective

The 140-case baseline includes real Redis tests and seven added cases. The default dev runtime lacked comrak. An existing validation image and verified local browser and parser assets passed broad preflight. The expanded 180-case run used a disposable Redis socket to run the uploaded-DEM case. Comparing fresh graphs avoided attributing existing catalog drift to this change. The full run stopped at a previously reproduced native climate API mismatch. Local acceptance covers the scoped worker behavior.

Initial plan recorded 2026-12-13 23:42 UTC to bound the refactor.

Revised 2026-12-13 23:51 UTC to record the actual runtime, readback and gate results for implementation commit `59405f01d`.
