# Pollutants integration tracker

**19 December 2026 UTC · Planning and offline evidence**
[Brief](package.md) · [Active plan](prompts/active/implementation.md) · [Decision draft](artifacts/20261219_contract_decision.md) · [Evidence](artifacts/evidence.md)

| Task | Status | Acceptance evidence or remaining action |
| --- | --- | --- |
| POL-01 · Scope | D1–D4 settled | [Operator decisions](artifacts/20261219_review.md#operator-decisions) and [example provenance](artifacts/constituents.md). The production checkpoint is tracked separately in POL-03. |
| POL-02 · Control exercise | Tested offline | [Try the list](artifacts/control.html). Add examples, edit while off, enable, try Custom and delete selected rows. [Light](artifacts/control.png) · [Dark](artifacts/control-dark.png). The trial does not save to a project. |
| POL-03 · Production checkpoint | Pending | Approve the named scope, promote owner contracts, complete two independent reviews and record resolutions and the standalone ancestor here. |
| POL-04 · Selection and persistence | Pending | Verify both sidecars, expose modes, add the Pure card and prove a legacy to v1 round trip without a stale value blocking launch. |
| POL-05 · Preparation and Bootstrap | Hook feasibility checked | Test actual prepared inputs, spatial edits, no-prep, changed-checkout rejection and all three publication inventories. |
| POL-06 · Report | Two-year arithmetic verified | Compare the working graph and table with [reference totals](artifacts/evidence.md#example-table-for-the-proposed-report). Test missing and duplicate dates, wet and dry periods, and leap years. |
| POL-07 · Maps | Pending | Check statistics, geometry joins, signed change and mass units across two constituents and reaches. |
| POL-09 · Omni | Scope confirmed, [native replay passed](artifacts/evidence.md#mixed-source-contrast-replay) | Verify global inheritance, mixed-source hill maps, routed totals, stale sources and access in actual scenario and contrast jobs. |
| POL-08 · Guide and acceptance | Pending | Author Usersum last, including the distinction from WEPP-WQ N and P. Capture live workflow, security, correctness and recovery evidence before closing. |

## Review results

Three independent planning reviews on 19 December identified [13 findings and four decisions](artifacts/20261219_review.md). The author accepted all findings and all three reviewers confirmed proposal coverage at 18:43 UTC. [Security triage](artifacts/20261219_security_review.md) is high for the future integration. The [one-row parser probe](artifacts/evidence.md#request-shape) and [two-hill receipt replay](artifacts/evidence.md#two-hill-replay) reproduce two integration hazards. No production code or canonical contract was changed.

D1 was settled after that review. Include Omni scenarios and contrasts under one global project configuration. The expanded scope still needs canonical review.

D3 is settled. Keep the phosphorus examples unchanged and explain the reduced-order tracer model in the control, report and guide. [Adding phosphate left the original tracer results unchanged](artifacts/evidence.md#independent-tracers).

D2 and D4 were approved on 19 December 2026. Protect uncommitted Bootstrap edits and require confirmation before replacing committed spatial values. Persist the last accepted full Run or Prep draft, including incomplete rows when off. No-prep uses the checkout without saving the form.

At 19:20 UTC the operator approved the exact matrix, parallel work and local commits. See [checkpoint reviews](artifacts/20261219_review.md#independent-canonical-reviews) and [ADR-0184](../../adrs/ADR-0184-pollutant-examples.md).

## Operator direction

Keep WEPP Exec and WEPP UI unchanged. Reuse WEPP Advanced Options and Omni. The offline list includes 19 examples plus Custom. No constituent is preselected for a run. Preserve the list while off. A switch to a legacy executable must leave the list inactive until explicitly re-enabled. Read-only users can inspect settings and results.

Use two graph modes and a full-period table independent of chart zoom. Gate legacy phosphorus prep by executable support. Regenerate stale passes now and defer HBP mutation. Map signed year-end change as a net quantity and omit CV for this layer. Give Bootstrap users a clear source indication and prevent a normal preparation from silently replacing per-hill edits.

## Review and handoff

The preview has no production security impact. Integration will consume user-controlled input through both browser and Git paths. Review authorization, lease ownership, input validation, query restrictions, output freshness and escaping against real boundaries before release. No production checkpoint, remote integration, binary change or deployment is claimed.
