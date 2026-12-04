# Fork stall detection tracker

Opened 2026-12-04 UTC. Current phase is reviewed design. RQ maintainers own implementation, security reviewers own containment review, and operations owns service-identity qualification. [Package](package.md) · [ExecPlan](prompts/active/implementation.md) · [Occurrence register](https://github.com/rogerlew/wepppy/issues/778)

## Task board

- [x] Capture incident evidence, continuous-dispatch decision and affected consumers.
- [x] Obtain independent RQ, security and acceptance reviews and disposition design findings. [Correctness](artifacts/20261204_correctness_review.md) · [Security](artifacts/20261204_security_review.md)
- [ ] Gather calibration samples and select supported signals and detection bounds. Record an ADR and update authoritative run-page, cancellation and operational contracts.
- [ ] Implement attempt-scoped termination and protected handoff. Verify retention and claim reconciliation.
- [ ] Run negative cases, the consecutive-stall sequence, overlap and artifact acceptance. Repeat security and correctness review with direct implementation evidence.
- [ ] Record release decision, follow-up observations and any rollback in issue 778.

## Decisions and risk

2026-12-04 UTC — Fail each confirmed copy stall individually and continue dispatch automatically. Preserve writer exclusion only for overlapping resources. Any host-wide failure may cause subsequent attempts to fail on their own evidence. The sole worker, pre-enqueue replacement and retained-tree maintenance lease are the critical boundaries. All design findings have dispositions; execution and validation remain pending.

## Observation and retirement

Baseline was a healthy heartbeat during an immobile copy and six waiting jobs. For the first week of authorized rollout record attempt duration since last real progress, stop-to-next-dispatch time, confirmed process exit, cleanup/conflict outcomes, false stops and first healthy artifact. A healthy slow fork being stopped, an unrelated job blocked on an abandoned lease, or late writes after replacement are rollback signals. Operations owns disabling enforcement while preserving live exclusions. Reassess detector thresholds against real occurrence evidence before changing or retiring them.
