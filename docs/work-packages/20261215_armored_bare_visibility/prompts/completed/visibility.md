# Separate Armored Bare visibility from the Soils preference

## Purpose and progress

Maintain this plan under docs/prompt_templates/codex_exec_plans.md. A preset author should be able to expose the advanced control independently of its initial checked state.

## Progress

- [x] 2026-12-15 19:33 UTC. Inspect config handling and how the Soils template consumes Disturbed.
- [x] 2026-12-15 19:34 UTC. Amend the proposal and check the four boolean combinations and locale exceptions.

## Surprises & Discoveries

The template already consumes disturbed.sol_ver. No second source of configuration in the browser is necessary.

## Decision Log

2026-12-15 UTC. The operator requested a visibility property on Disturbed. Keep the Soils preference and automatic detection scope separate so a presentation change cannot change simulation inputs.

## Work and acceptance

From the task worktree at f7e4b6c69 inspect wepppy/nodb/mods/disturbed/disturbed.py and wepppy/weppcloud/templates/controls/soil_pure.htm. Update docs/ui-docs/contracts/armored-bare.md with a proposed property, config example, missing-key behavior and acceptance cases. Check the example with Python configparser and validate the contract and package with wctl --project-dir "$PWD" doc-lint and git diff --check. Rerun those read-only checks after edits. No runtime edits.

## Outcomes & Retrospective

The proposed property defaults to hidden and leaves automatic assignment under the Soils preference. The example and four combinations passed static checks. No application behavior was exercised.

Closed 2026-12-15 19:34 UTC after recording the visibility decision and validation.
