# Reconcile selected Bare with verified outcrop

Maintain this plan per docs/prompt_templates/codex_exec_plans.md. A project with automatic armor enabled should use the same soil test for mapped and explicitly selected natural Bare. Observe the change after rebuilding soils and preparing WEPP inputs.

## Progress

- [x] 2026-12-18 06:10 UTC — Read the archive and independently count aligned cells.
- [x] 2026-12-18 06:13 UTC — Review and commit the contract checkpoint.
- [x] 2026-12-18 06:17 UTC — Reproduce with synthetic rasters and correct the classifier.
- [x] 2026-12-18 06:21 UTC — Verify private rebuild and model response.
- [x] 2026-12-18 06:28 UTC — Finish checks and independent review. Four failing checks reproduced on the parent.

## Surprises & Discoveries

One of 29 mapped Bare cells on 381 belongs to a different soil. The current 28 joint votes correctly fail the old rule. On 591 only 23 of 60 cells map to Bare.

## Decision Log

2026-12-18 06:11 UTC — Codex proposes counting the original verified soil on the full footprint because the selected management already applies to the entire modeled unit. Keep joint evidence and existing safeguards. Scientific approval remains separate.

## Plan of work and compatibility

In wepppy/nodb/armored_bare.py extend _overlap and _decisions. Each hillslope or overland flow element has its own denominator. Add soil and mapped evidence to new candidate rows only. Preserve cells, joint, reasons and saved origins. No migration, new preference or Parquet schema. The status template reads reason totals and the route and completion trigger read enabled. Neither needs new fields. Verify legacy reads and the actual generated files. Keep the soil completion and reversal path unchanged.

## Milestones and validation

In the task worktree review the domain contract and ADR, then commit the checkpoint separately. Add regressions to tests/nodb/mods/disturbed/test_armored_bare.py. Run wctl run-pytest --profile python -- tests/nodb/mods/disturbed/test_armored_bare.py before and after. Expect 381 to change from 31 to 998. Check threshold, missing data, sibling elements, user edits and rollback. Use the validation image and parser options in the tracker for wctl run-pytest -- tests --maxfail=1 and the ADR and documentation gates.

Use a private, path-rebound copy of /home/workdir/wepp-forest-rs-blackwood-120/target/blackwood/fresh/input/straightforward-periodical and disposable loopback Redis. Follow docs/work-packages/20261215_armored_bare_implementation/artifacts/rebuild.py from the original soil profiles through SOILS_BUILD_COMPLETE and WEPP preparation. Compare persisted state, both summaries and generated management, soil and PMET inputs for enabled, disabled and repeated builds. Expect only 381 and 591 added, 22.32 ha total. Run the pinned v120 write-pass for 1980–86 with regenerated files and sum daily pass-boundary data. Preserve the original studies. Retry from a fresh copy on failure. Uncheck and rebuild soils and WEPP inputs to reverse automatic selections.

## Outcomes & Retrospective

Archive baseline reproduced. Only 381 and 591 changed and the repeated inputs were stable. See [readback](../../artifacts/validation.md).

Revision 2026-12-18 06:11 UTC — Initial plan records the data compatibility and regression strategy before implementation.

Revision 2026-12-18 06:21 UTC — The private replay requires project config reading and fresh catalog coordination. Recorded rebuild evidence and runtime prerequisites.

Revision 2026-12-18 06:28 UTC — Closed the local exercise after independent first-build comparisons and review. The [tracker](../../tracker.md) records preexisting test failures. Keep scientific adoption separate from the observed model sensitivity.
