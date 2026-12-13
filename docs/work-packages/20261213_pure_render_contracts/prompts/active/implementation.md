# Organize Pure render tests by template family

Maintain this ExecPlan under `docs/prompt_templates/codex_exec_plans.md`.

## Purpose and context

A contributor should be able to locate a control's setup and checks together and run the existing command for all Pure templates. The original `tests/weppcloud/routes/test_pure_controls_render.py` has 164 tests before parameter expansion and 4,725 source lines. Its module marker categorizes them as route tests. Three other modules import its Jinja environment fixture and CI names four individual cases.

## Progress

- [x] 2026-12-13 23:16 UTC. Inspect callers, test sizes and the default image failure.
- [ ] Establish the passing reference and document any existing failures.
- [ ] Group related tests, share repeated setup and compare test bodies.
- [ ] Run focused and broad validation, record outcomes and archive.

## Surprises & Discoveries

The default image lacks comrak. The existing comrak validation image ran the real templates and exposed an obsolete expectation of ten maturity badges. The public Palouse card adds one.

## Decision Log

2026-12-13 23:16 UTC. Keep one collection module with explicit imports to preserve pytest selectors and avoid duplicate discovery. Group tests by subject, allowing execution order to change. Resolve stale expectations separately against `docs/schemas/project-creation-policy.md` and the public card route test before measuring extraction parity.

## Plan of Work

First capture the baseline using the commands below. Verify any failures against current contracts. Keep corrections in their own commit and retain the corrected results for comparison.

Next move related functions into ordinary modules under `tests/weppcloud/routes/pure_controls/`. Use a shared module for template paths and fixtures. Retain the cached read-only environment and the fresh mutable environment. Register pytest assertion rewriting so failed expressions still report their operands. Reduce repeated render setup for Interfaces and dataset compatibility without changing the test cases.

Finally compare every case by its pytest identifier, including parameter values. Compare assertions and decorators with Python's abstract syntax tree, which represents expressions independently of whitespace. Exercise fixture consumers and record any independent broad failure in the tracker.

## Concrete Steps and validation

From the task worktree root, select the existing comrak image through the Compose override in the tracker. Run the following before and after extraction.

    p=tests/weppcloud/routes/test_pure_controls_render.py
    wctl run-pytest --profile python -- "$p" -q -rA
    wctl run-pytest --profile python -- tests/weppcloud/routes/test_{disturbed_panel_policy,poweruser_onboarding_presentation,postfire_report_bp,weppcloud_site_interfaces_route}.py -q
    wctl run-pytest --preflight-only -- tests
    wctl run-pytest tests --maxfail=1

Compare sorted PASSED lines, preserving duplicates. Expect all 316 render cases to pass. Use `tools.code_quality_observability.analyze_python_text` on each file to compare maximum file and function sizes. Run `wctl check-test-stubs`, `git diff --check` and `wctl doc-lint --path` on changed Markdown.

## Idempotence and Recovery

Rerun the checks in the isolated worktree with source frozen. Revert the extraction commit alone to recover the single file with corrected expectations. No persisted project data changes.

## Outcomes & Retrospective

Baseline validation in progress. The [tracker](../../tracker.md) retains results.

Revision 2026-12-13 23:16 UTC. Created the plan with separate contract verification because the existing test failed before extraction.
