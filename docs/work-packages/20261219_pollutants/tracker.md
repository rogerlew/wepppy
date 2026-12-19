# Pollutants integration tracker

**19 December 2026 UTC · Validated locally and on Forest**
[Brief](package.md) · [Completed plan](prompts/completed/implementation.md) · [Approved decisions](artifacts/20261219_contract_decision.md) · [Evidence](artifacts/evidence.md)

| Task | Status | Acceptance evidence or remaining action |
| --- | --- | --- |
| POL-01 · Scope | D1–D4 settled | [Operator decisions](artifacts/20261219_review.md#operator-decisions) and [example provenance](artifacts/constituents.md). The production checkpoint is tracked separately in POL-03. |
| POL-02 · Control exercise | Tested offline | [Try the list](artifacts/control.html). Add examples, edit while off, enable, try Custom and delete selected rows. [Light](artifacts/control.png) · [Dark](artifacts/control-dark.png). The trial does not save to a project. |
| POL-03 · Production checkpoint | Complete | Approved matrix, [independent reviews](artifacts/20261219_review.md#independent-canonical-reviews) and contract ancestor `5f78e070233368220cd26e14c178b8a491a20f16`. |
| POL-04 · Selection and persistence | Complete | [Compiled browser form and real NoDb saves](artifacts/20261219_qa_review.md#browser-to-project-settings). |
| POL-05 · Preparation and Bootstrap | Complete | [Worker, Git and publication checks](artifacts/20261219_validation.md). |
| POL-06 · Report | Complete | [Native outlet totals and graph](artifacts/20261219_qa_review.md#generated-results-in-the-report) and [two-year reference](artifacts/evidence.md#example-table-for-the-proposed-report). |
| POL-07 · Maps | Complete | [Annual projections and deck.gl checks](artifacts/20261219_qa_review.md#maps-and-omni). |
| POL-09 · Omni | Complete | Mixed passes and annual rows match a fresh two-hill run in all three Parquets. Verified changed-source and stale-child rejection. |
| POL-08 · Guide and acceptance | Complete locally | [Usersum guide](../../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-pollutants.md) and [validation record](artifacts/20261219_validation.md). |

## Review results

Three independent planning reviews on 19 December identified [13 findings and four decisions](artifacts/20261219_review.md). The author accepted all findings and all three reviewers confirmed proposal coverage at 18:43 UTC. [Security triage](artifacts/20261219_security_review.md) is high for the future integration. The [one-row parser probe](artifacts/evidence.md#request-shape) and [two-hill receipt replay](artifacts/evidence.md#two-hill-replay) reproduce two integration hazards. These findings preceded the contract checkpoint.

D1 was settled after that review. Include Omni scenarios and contrasts under one global project configuration. The checkpoint includes this expanded scope.

D3 is settled. Keep the phosphorus examples unchanged and explain the reduced-order tracer model in the control, report and guide. [Adding phosphate left the original tracer results unchanged](artifacts/evidence.md#independent-tracers).

D2 and D4 were approved on 19 December 2026. Protect uncommitted Bootstrap edits and require confirmation before replacing committed spatial values. Persist the last accepted full Run or Prep draft, including incomplete rows when off. No-prep uses the checkout without saving the form.

At 19:20 UTC the operator approved the exact matrix, parallel work and local commits. See [checkpoint reviews](artifacts/20261219_review.md#independent-canonical-reviews) and [ADR-0184](../../adrs/ADR-0184-pollutant-examples.md).

## Operator direction

Keep WEPP Exec and WEPP UI unchanged. Reuse WEPP Advanced Options and Omni. The offline list includes 19 examples plus Custom. No constituent is preselected for a run. Preserve the list while off. A switch to a legacy executable must leave the list inactive until explicitly re-enabled. Read-only users can inspect settings and results.

Use two graph modes and a full-period table independent of chart zoom. Gate legacy phosphorus prep by executable support. Regenerate stale passes now and defer HBP mutation. Map signed year-end change as a net quantity and omit CV for this layer. Give Bootstrap users a clear source indication and prevent a normal preparation from silently replacing per-hill edits.

## Review and handoff

The [independent correctness](artifacts/20261219_correctness_review.md), [security](artifacts/20261219_security_review.md) and [QA](artifacts/20261219_qa_review.md) reviews cover the runtime changes. See [validation](artifacts/20261219_validation.md) for the tested scope. The [Forest development run](artifacts/20261219_forest.md) verified the signed-in editor, published tables, report, dashboard and downloads on the development mount. Repeat with a read-only account and the published application and worker images at release.
