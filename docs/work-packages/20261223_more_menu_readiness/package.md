# More menu readiness

Opened 2026-12-23 UTC for WEPPcloud users and maintainers. On Forest, a slow download let users uncheck Readonly before the Project handler existed. The browser displayed an unsaved change. Make More visibly unavailable until it works, including on reports. Leave Mods, authorization, payloads and job processing unchanged.

Security impact is low. Only initial disclosure availability changes. No new authority, endpoint or storage is involved. A dedicated security artifact is unnecessary. Exit requires independent review, rendered keyboard and pointer checks, one successful submission on Forest and regression results. See the [tracker](tracker.md).

Closed 2026-12-23 UTC. [PR 881](https://github.com/rogerlew/wepppy/pull/881) gates the disclosure on Project initialization and adds the loading indicator and all-theme checks. [Review and comparison](artifacts/20261223_correctness_review.md) cover the Forest reproduction, usability findings and separate contrast follow-up. The [tracker](tracker.md) records the interrupted broad test. Rollout remains pending.
