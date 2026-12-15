# Execute Armored Bare for Disturbed

## Purpose and scope

Execute the operator's request following the proposal at 9ca4b4600 on task/armored-bare-implementation-20261215. Keep closed studies unchanged. Read docs/ui-docs/contracts/armored-bare.md for the interface and docs/prompt_templates/codex_exec_plans.md for plan maintenance. Distinguish accepted scope from experimental soil and management assumptions. No deployment or changes to shared runs.

## Progress

- [x] 2026-12-15 21:14 UTC. Trace the submitted advanced options, Disturbed hooks and source keys. Open a new execution package.
- [x] 2026-12-15 21:20 UTC. Recheck survey sidecars and compare H547 pilot scenarios against four archived controls.
- [x] 2026-12-15 21:40 UTC. Record scope, decisions and independent review before implementation.
- [ ] Implement approved behavior with direct regression coverage.
- [ ] Validate real artifacts, inputs and defaults and record limitations.

## Surprises & Discoveries

The previous packages all closed at validation and proposal scope. The soil builder already keeps both original survey map unit keys and substitution records. The Soils template already receives Disturbed.

## Decision Log

2026-12-15 UTC. Keep original study results and all existing defaults. Use an isolated branch and the existing controller, build route and soil completion hook. Never treat a missing profile or a different component as an automatic match.

## Work and verification

From /workdir/wepppy-armored-bare use the shared virtual environment /workdir/wepppy/.venv/bin/python. Check current contracts against docs/standards/contract-first-change-standard.md. Record the decision, two read-only reviews and disposition in artifacts before a standalone checkpoint. Validate the proposed config and legacy values in wepppy/nodb/core/soils.py and wepppy/nodb/mods/disturbed/disturbed.py. Trace template and controller submission through wepppy/microservices/rq_engine/soils_routes.py and wepppy/rq/project_rq.py. Inspect the resulting files as well as saved preferences. Run wctl --project-dir /workdir/wepppy run-pytest --checkout "$PWD" on focused tests and tests --maxfail=1. Exercise JS and rendered controls when changed. Use wctl doc-lint for changed documents and git diff --check. Use fresh scratch for repeats, never overwrite user projects. Record exact commands, results and follow-up in tracker.md.

## Outcomes & Retrospective

Pending. A completed study or passing unit tests alone cannot establish model conformance.

Created 2026-12-15 21:14 UTC for execution following the four design studies.
