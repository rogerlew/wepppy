# Organize Pure render tests by template family

Completed locally on 2026-12-13 at 23:26 UTC. The extraction preserved all 316 selectors. A separate change corrected stale public Palouse expectations. The repository-wide run stopped at an independent native climate error. See the [tracker](../../tracker.md) for commits and evidence.

This plan follows `docs/prompt_templates/codex_exec_plans.md`.

## Purpose and context

A contributor should be able to locate a control's setup and checks together and run the existing command for all Pure templates. The original `tests/weppcloud/routes/test_pure_controls_render.py` has 164 tests before parameter expansion and 4,725 source lines. Its module marker categorizes them as route tests. Three other modules import its Jinja environment fixture and CI names four individual cases.

## Progress

- [x] 2026-12-13 23:16 UTC. Inspect callers, test sizes and the default image failure.
- [x] 2026-12-13 23:18 UTC. Established a passing reference with three corrected Palouse expectations.
- [x] 2026-12-13 23:22 UTC. Grouped cases, consolidated setup and verified assertion and selector parity.
- [x] 2026-12-13 23:26 UTC. Verified consumers and CI selectors, reproduced the broad failure in isolation and archived the outcome.

## Surprises & Discoveries

The default image lacks comrak. The existing comrak validation image ran the real templates and exposed an obsolete expectation of ten maturity badges. The public Palouse card adds one.

## Decision Log

2026-12-13 23:16 UTC. Keep one collection module with explicit imports to preserve pytest selectors and avoid duplicate discovery. Group tests by subject, allowing execution order to change. Resolve stale expectations separately against `docs/schemas/project-creation-policy.md` and the public card route test before measuring extraction parity.

## Plan of Work

First capture the baseline using the commands below. Verify any failures against current contracts. Keep corrections in their own commit and retain the corrected results for comparison.

Next move related functions into ordinary modules under `tests/weppcloud/routes/pure_controls/`. Use a shared module for template paths and fixtures. Retain the cached read-only environment and the fresh mutable environment. Register pytest assertion rewriting so failed expressions still report their operands. Reduce repeated render setup for Interfaces and dataset compatibility without changing the test cases.

Finally compare every case by its pytest identifier, including parameter values. Compare assertions and decorators with Python's abstract syntax tree, which represents expressions independently of whitespace. Exercise fixture consumers and record any independent broad failure in the tracker.

## Concrete Steps and validation

From the task worktree root, use the validation images and broad runtime options in the tracker. Run the render command before and after extraction. Then exercise consumers and the repository gate.

    p=tests/weppcloud/routes/test_pure_controls_render.py
    wctl run-pytest --profile python -- "$p" -q -rA
    wctl run-pytest --profile python -- tests/weppcloud/routes/test_{disturbed_panel_policy,poweruser_onboarding_presentation,postfire_report_bp,weppcloud_site_interfaces_route}.py -q
    wctl run-pytest --preflight-only -- tests
    wctl run-pytest tests --maxfail=1

Compare sorted PASSED lines, preserving duplicates. Expect all 316 render cases to pass. Use `tools.code_quality_observability.analyze_python_text` on each file to compare maximum file and function sizes. Run `wctl check-test-stubs`, `git diff --check` and `wctl doc-lint --path` on changed Markdown.

## Idempotence and Recovery

Rerun the checks in the isolated worktree with source frozen. Revert the extraction commit alone to recover the single file with corrected expectations. No persisted project data changes.

## Outcomes & Retrospective

All 316 cases passed on both the corrected single file and the extraction. The longest function went from 159 to 120 lines. The 91 related checks passed. The broad run stopped when the climate binding rejected `raw_tdmean_c`. A single-test rerun produced the same TypeError. The [tracker](../../tracker.md) retains results.

Revision 2026-12-13 23:16 UTC. Created the plan with separate contract verification because the existing test failed before extraction.

Revision 2026-12-13 23:23 UTC. Recorded the extracted suite and passing reference after comparing every pytest identifier and assertion.

Revision 2026-12-13 23:26 UTC. Archived with local acceptance and the independent full-suite limitation.
