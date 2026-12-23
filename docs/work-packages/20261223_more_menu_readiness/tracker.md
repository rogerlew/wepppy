# More menu readiness tracker

- 2026-12-23 21:35 UTC. Started at `c896c3f5d4672ff32673786e8834cb5d7cbf364a`. Reproduced on Forest at 6 Mbps and 100 ms latency. Both early unchecks sent zero requests. A click after initialization worked at the same speed.
- Initial scope recorded before implementation. See the [decision](artifacts/20261223_contract_decision.md).
- 2026-12-23 21:37 UTC. Contract reviewed and committed at `65c342991b7b15531984b859d9df4a6ba8416e3f` before changing tests or implementation.
- 2026-12-23 21:40 UTC. [Independent correctness review and browser evidence](artifacts/20261223_correctness_review.md) passed. All 332 Pure rendering cases, 1,195 Jest cases and 11 Node tests passed. ESLint passed. Broad validation pending.
- 2026-12-23 21:53 UTC. The initial fill and ellipsis looked actionable. Restore conformance to [More menu readiness](../../ui-docs/controller-contract.md#more-menu-readiness) with an explicit loading cue. Add [Theme Lab coverage](../../ui-docs/theme-metrics.spec.md#more-menu-readiness) and review rendered pairs across the catalog. No change to readiness or permissions.
- 2026-12-23 21:56 UTC. Both usability reviewers accepted [the revised image and measurements](artifacts/20261223_correctness_review.md#theme-review) after correcting the translucent light Ayu text.
- 2026-12-23 22:01 UTC. Candidate `4d1626239` passed all 70 More checks across 14 themes, 338 Pure and gallery tests, 1,195 Jest tests, 12 Node tests, ESLint and focused Chromium axe checks for the report controls.
- Broad isolated pytest on `c5405c217` stopped after 8,149 passes and 325 skips. `tests/rq/test_directory_lock_cleanup.py::test_real_redis_cancellation[cancel]` exceeded its 20-second observation window twice and passed alone with numerical libraries limited to one thread. The remainder of the broad suite was unverified. No changes to RQ or runtime configuration.
- 2026-12-23 22:03 UTC. Another 69 postfire, Disturbed and PowerUser report tests passed. Final review approved the header and recommended a stricter icon check. The metrics now require a painted hourglass path.
