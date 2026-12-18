# Fork diagnostics tracker

2026-12-18 UTC. The [plan](prompts/completed/implementation.md) covers the
[contract decision](artifacts/20261218_contract_decision.md).
Checkpoint 22908802a6dc27bf6111d43fbd432dedc55ec4f6 accepted after independent reviews.

## Local evidence

- Before the patch, six Python cases failed, including the real null device
  and missing controlled failure. The jsdom poll reproduced the generic
  overwrite. After wiring the existing controlBase summary, 30 console tests
  passed and then 1,143 Jest and nine Node tests passed.
- Default isolated preflight lacked Comrak, Node assets and parser provenance.
  The existing wepppy-palouse-beta6-validation:local image with test-only
  Compose overrides, private scratch, matching hangman-browser-runtime and
  verified parser binaries passed preflight f0202b8338d04485aa631b37101a6988.
- The live stream masks paths through sanitize_progress. Keep that protection
  and show approved directory labels in the polled summary.

## Final checks

The [correctness review](artifacts/correctness_review.md) and
[security review](artifacts/security_review.md) have no open medium or high
findings. Corrected SEC-01, narrowed handling to guard entry and added the
generic failure regression. The focused rerun with disposable Redis passed
319 tests (a43cc75095664c1291ea3b43d758cc29). Frontend lint, 1,144 Jest,
nine Node tests and changed broad exception enforcement passed.

Chromium rendered the Jinja fork control with the real HTTP helper, controlBase
and fork console. Synthetic submission, jobstatus and jobinfo responses with
no live stream produced the two directory names, migration advice and error
ID. The submit button was enabled and cancellation hidden.

The stable final broad run with tests --maxfail=1
(42e8ce3b70e94607870e8df129885587) stopped after 359 passes, 27 skips and
99 deselections. The installed cli_revision rejects raw_tdmean_c in
test_historic_dewpoint_floor_uses_repaired_minimum, a
[previously reproduced failure](../20261217_blackwood_outcrop/tracker.md#test-environment).
The earlier run overlapped edits and is excluded. No climate code changed.
No rollout or automatic job replay. Queue routing and permissions remain unchanged.
