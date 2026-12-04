# Implement the Agriculture scenario comparison report

Enable growers and advisers to compare purchased nitrogen cost with erosion and nutrient losses for the same land and weather years. Enter through a Palouse project's Omni results and check the worked wheat example in the [report specification](../../../../schemas/agriculture-scenario-report.md). Maintain this living plan according to docs/prompt_templates/codex_exec_plans.md.

## Progress

- [x] 2026-12-04 01:17 UTC. Drafted the package and acceptance workflow.
- [x] 2026-12-04 01:31 UTC. Confirmed executed fertilizer grades, per-crop calendar, annual physical fields and chemistry on Forest. Reconciled area precision in ADR-0164.
- [x] 2026-12-04 01:38 UTC. Verified editable parent price, legacy reads, Unitizer and cross-session zero in the browser.
- [x] 2026-12-04 01:39 UTC. Wired the report into the ordinary Omni parent control and verified its base-only link and actual seven-target comparison.
- [x] 2026-12-04 UTC. Browser, numerical, security and regression evidence recorded. The broad pass identified a malformed JSON ordering regression, repaired in `d6be0f0db`. Replayed all WEPPcloud tests successfully after the fix.

## Milestone 1 — Reconcile inputs

From the repository root, read docs/schemas/agriculture-scenario-report.md, docs/ui-docs/contracts/gl-dashboard-wepp-wq.md and docs/adrs/ADR-0162-palouse-wheat-lentil-calendar.md. Inventory the supplied Forest project's completed parent and children, run-local chemistry interchange, physical runoff and sediment fields, executed fertilizer schedules and product analyses. Trace one application from product mass through its nutrient fraction and OFE (overland flow element) area. Record actual keys, units, date basis and provenance in the package artifacts. Test that absent child output cannot inherit base values. Verify ADR-0164 against the dated default and the worked example before merging code.

The Forest project is mounted at /wc1/runs/fr/fractious-injustice. Its six children are agriculture_201, 203, 211, 212, 213 and 82. The base and children contain 1986–2024 annual physical outputs and 144 dated chemistry schedules per target. At base hillslope 1 in 1986 the annual physical table records 5,239 m³ runoff, zero kg sediment yield and 9.362 ha. Check those units and the calculated depth independently. For the wheat–lentil example use treatments 221 and 222 in a separate run. Capture effective years and area per measure when partial coverage differs.

## Milestone 2 — Save and reload a project price

Extend WeppWq in wepppy/nodb/mods/weppwq/__init__.py with an additive price property and locked setter. Legacy objects with the property absent return 1.19 divided by 0.45359237 USD/kg N without writing on read. Validate finite nonnegative input. Preserve unrelated WQ state and management ownership. Add currency-mass to wepppy/nodb/unitizer.py, regenerate the browser map using the existing builder and verify both directions and preference defaults. Use the explicit editor check in wepppy/weppcloud/routes/readme_md/readme_md.py as permission precedent and the existing protected-project/lifecycle write guard. Explicitly authorize parent GET and POST; a read-capability decorator or the generic owner flag alone is insufficient. Honor the existing viewer presentation resolver in wepppy/weppcloud/user_preferences.py. Verify team editor, anonymous reader, signed-in nonmember, private, readonly and protected projects. Use a durable refresh under lock and reapply the scalar on a safely retryable stale update. Test concurrent unrelated state survives. Exercise the price through a protected project write, read it from a fresh session, reverse reference scenario, and change units. Include a zero, unauthorized caller, failed save and unchanged-price unit toggle.

## Milestone 3 — Deliver the report

Start at wepppy/weppcloud/routes/nodb_api/omni_bp.py and the parent Omni control. Its summary fragment depends on completed children. Verify base-only navigation through the normal run page. Use the existing Omni scenario listing and report conventions. Read target-local records and compare complete matched agricultural hillslope years with modeled area weighting. Join application dates to their receiving crop and keep phase and annual denominators distinct. Calculate fertilizer material costs, the optional wheat break-even, runoff depth, hillslope sediment delivery, and the six dashboard nutrient measures. Project required columns and aggregate all six chemistry measures together server-side in one scan per target. Return compact summaries to the browser. Reuse summaries on price or reference changes and record observed first-load time and transferred payload on the seven-target Forest case. Keep independent sections usable on partial data. Render the saved price and unit basis, absolute values and signed reductions. Add the link, controls, printable report and help. Exercise public read, editor save, a child reference, one target, incomplete data and empty matches in the browser.

## Milestone 4 — Verify and hand off

Use the Forest run fractious-injustice/palouse-agriculture for read-only comparison and a writable representative copy for persistence. Independently calculate values from the consumed input schedules and native/interchange outputs and reconcile them to the rendered cells. Record target IDs, matched area, years, units, date, build and exact artifact paths. Verify $53.55 per treated wheat acre, $26.78 per rotation acre/year and 7.65 bu/treated acre for the specified pair and illustrative price. Run scoped pytest and frontend tests during iteration, then wctl run-pytest tests --maxfail=1, wctl run-npm lint and wctl run-npm test. Inspect print and keyboard behavior. Close implementation correctness and security reviews against actual evidence. A rejected edit preserves the durable value. After an uncertain write outcome, reload the authoritative state before retrying. Rollback removes the report entry and readers of the optional property without rewriting projects.

## Surprises & Discoveries

The wheat application can precede its harvest by a calendar year. Calendar spending and crop-phase spending require different groupings.

The qualification project contains both 221 and 222, but the base is agricultural on only one unchanged hillslope. Comparing all targets there can legitimately show equal costs. The report supports selecting just two children to expose the actual program difference on their shared cropland.

## Decision Log

2026-12-04 01:17 UTC. A parent-owned price makes every child comparison use the same economic assumption and remains reproducible across sessions.

## Outcomes & Retrospective

Three independent reviews completed and were dispositioned in artifacts/20261204_scaffold_review.md. The WIP checkpoint is `a753c1e12`; application changes are in `24a6298b1`. The linked correctness and security reviews retain direct model, browser and persistence evidence. Broad-suite coverage completed in two stages as documented in the tracker.
