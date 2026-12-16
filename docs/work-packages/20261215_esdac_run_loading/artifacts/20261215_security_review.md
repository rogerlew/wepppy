# Security review of ESDAC run loading

At 2026-12-16 00:32:10 UTC the independent security reviewer examined the candidate on fix/esdac-run-loading against ce699cf81. Review covered the public run-page presentation, the Soils loader and regression tests. Treat public route edits as requiring review. The actual exposure change is low. No new endpoints, permissions, secret handling, storage or deployment mechanisms.

## Surface checks and verdict

- Authorization, capability resolution, read-only state and validation remain in place. Only the known profile exception becomes a local error. Unrelated failures still use the established error handling.
- Only validated numbers or blanks reach fields. The warning excludes raw data. Hostile strings are covered by rendering tests.
- Legacy aliases are restricted to stored profiles. Writes continue through normal locked setters. Omitted or malformed inputs cannot use the invalid profile to start a build. No change to the trust assumption that NoDb snapshots are application data.

Pass with no unresolved findings. The reviewer read the implementation and tests. The [correctness review](20261215_correctness_review.md) records execution evidence.
