# Validate Armored Bare before implementation

## Purpose and boundaries

Decide what soil-data-access can reliably say about a SSURGO map unit and record the Soils control users would see. This assessment authorizes no production edits, parameter adoption or deployment. Follow docs/prompt_templates/codex_exec_plans.md.

## Progress

- [x] 2026-12-15 17:59 UTC. Confirm validation and contract only, inspect service metadata and locate soil controls.
- [x] 2026-12-15 18:03 UTC. Compare live responses against the pinned national source and reproduce the prior filter.
- [x] 2026-12-15 18:05 UTC. Inspect disagreements, define unknowns and test counterexamples.
- [x] 2026-12-15 18:09 UTC. Check 349 cold and warm builds for selected component and file agreement.
- [x] 2026-12-15 18:11 UTC. Write the Soils and config contract, record review outcomes and verify artifacts.
- [x] 2026-12-15 18:14 UTC. Confirm the local source hash against the manifest, regenerate the comparison and verify the paired outputs. Close the validation study.

## Surprises & Discoveries

The live component query lacks component kind, major status and map unit kind. The restrictions query lacks depth. The texture cache keeps a single row without the representative flag.

## Decision Log

On 15 December 2026 Codex chose to measure the existing service projection separately from full-source rules. A missing column cannot be treated as positive evidence. The operator chose validation and a contract only.

## Outcomes & Retrospective

The earlier 172 matches included four shrub conflicts. The full-source comparison found eight additional strong candidates. Only 51 of the 60 stronger candidates had a matching generated profile. The control remains proposed. Actual exposed-area and field error rates remain unknown.

## Context and milestones

Use /workdir/wepppy-armored-bare at 2df8d289a. The preceding package docs/work-packages/20261215_armored_bare defines a 172-unit screen. A MUKEY identifies a soil map unit. A COKEY identifies one of its components. Compare the national file in /workdir/soil-data-access/data/national/extracted with the live soil-api container on wepppy-net using the existing WEPPpy JSON client. Start with map units and all components, then check surface evidence on candidate and control components. Count positives, disagreements, explicit negatives and insufficient evidence. Inspect named misses and false alarms with independent survey attributes. Keep all processing read-only and store evidence under this package's artifacts directory.

Write the intended settings, precedence, scope, reset behavior and acceptance cases in docs/ui-docs/contracts/armored-bare.md. Record scope and rationale in the package decision. Check wepppy/weppcloud/templates/controls/soil_pure.htm, wepppy/microservices/rq_engine/soils_routes.py and wepppy/nodb/core/soils.py. No shipping work is in scope.

## Validation and recovery

From the task worktree run the commands recorded in package.md, using /workdir/wepppy/.venv/bin/python. Stop on wrong release, incomplete responses or inconsistent controls. Repeat any failed read into fresh scratch, without altering the running database. Compare retained totals and identifiers with generated files. Run wctl --project-dir "$PWD" doc-lint on the package and contract and git diff --check. No services, dependencies or permissions are added.

Created 2026-12-15 17:59 UTC for the operator's validation work package.

Revision 2026-12-15 18:09 UTC. The builder may use a minor soil inclusion even with a rock-majority unit. Added a scratch base-file and sidecar comparison in artifacts/build.py and artifacts/verify_builds.py. Verify exact selected component and scientific file contents, ignoring the generated Build Date line only. No project state is written.
