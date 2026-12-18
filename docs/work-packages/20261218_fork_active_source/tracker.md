# Fork admission tracker

The starting revision is `932ad0b3c1e8e1c964e5b5e712fc5966dab4477f`. The [decision](artifacts/20261218_contract_decision.md) has [two independent acceptances](artifacts/20261218_contract_reviews.md). Checkpoint `0fe8dd68612b1b44914dcb5d2ee360ef28bb40a0` precedes all test and implementation edits. Implementation verified locally on 2026-12-18. No integration or production changes.

## Evidence

- The [correctness review](artifacts/20261218_correctness_review.md) and [security review](artifacts/20261218_security_review.md) closed all findings. Guards change admission only. The fork enqueue site, queue, worker and dependency graph are unchanged.
- The disposable worker initially failed to start because its test helper lacked the Redis pool keyword. With that fixture fixed, the original route returned HTTP 200 for the held child (receipt `6875e654690746b29eff94a138323fba`). The first candidate correctly returned 409. The test then accounted for canonical error IDs and details.
- `wctl run-pytest --profile python --` with the paths below passed all 250 tests, including the held child, successful retry, denial without target writes and malformed Redis hashes. Receipt `d6e1ba9be21e410a9771373bd0de494a`. The existing RQ lifecycle worker uses a private disposable Redis socket via RQ212_TEST_REDIS_SOCKET. No production jobs were manipulated.

      tests/microservices/test_fork_source_activity.py
      tests/microservices/test_rq_engine_fork_archive_routes.py
      tests/rq/test_vector_archive_recovery.py
      tests/rq/test_vector_fork_retention.py
      tests/rq/test_rq212_lifecycle.py::test_success_result_retention_strict_release_and_no_webhooks
      tests/weppcloud/routes/test_usersum_bp.py
      tests/weppcloud/test_usersum_template_wiring.py

- The default image lacked Comrak. Isolated validation used wepppy-palouse-beta6-validation:local, private scratch, hangman-browser-runtime and both provenance-checked parsers. Broad preflight passed (`6eb853088f67471dad23206499bce459`). The full `wctl run-pytest` with those assets and `-- tests --maxfail=1` stopped after 359 passes, 27 skips and 99 deselections. The installed cli_revision rejected raw_tdmean_c in test_historic_dewpoint_floor_uses_repaired_minimum (`a51a3f71e6a849c8a5ffce2ccc8a2101`). This matches the [previously reproduced climate failure](../20261217_blackwood_outcrop/tracker.md). Full-suite qualification remains open.
- Scoped Markdown lint, Usersum link validation, git whitespace and changed-file broad exception enforcement passed. Observe-only quality reporting ran without radon. The route already exceeds the size target. The new helpers isolate job identity and activity checks and reuse the existing traversal and locks.
