# Internal access notifications security review

## Scope and review basis

Independent security review, 2026-12-09 UTC, on `feat/internal-access-notifications`. The review covers the feature access store and web/CLI callers, Profile preference, notification inbox, mail templates, recipient and link selection, and related fixtures. Security impact is high because administrator-authored text now leaves the application through the existing mail transport. The account and notification [contracts](../../../schemas/user-notifications-contract.md#internal-access-events) establish the private audience. The [correctness review](20261209_correctness_review.md) covers functional and visual acceptance.

## Findings

| Finding | Severity | Disposition |
| --- | --- | --- |
| The old inbox checked for an authenticated principal without checking the kind of authentication. The inbox now holds private reasons and its transport contract requires a browser session on all three routes. | Medium | Updated the common inbox guard to require an active resolved browser-session identity and its matching session account. The normal anonymous HTML redirect, JSON denial and global CSRF precedence are retained. |
| A database writer error may include administrator-entered values in exception text or PostgreSQL failing-row diagnostics. | Medium | The inbox writer now replaces database exceptions with an event reference and exception class before control returns to the feature-access error handler. The original exception is excluded from the diagnostic chain. |

## Surface checks

The new Profile preference accepts only the signed-in user's valid browser form. The handler checks the session and CSRF, rejects unexpected fields, and binds the account ID to the session identity. The store locks the account before changing preferences or deciding membership delivery. Missing preference rows opt in. The migration uses an additive account column and preserves other preferences. Changing delivery preferences grants no project or feature access.

A committed event has a single account ID and a matching private inbox recipient. Group and acceptance writes retain their existing authorization and row locks. An unchanged submission produces no event. HTML templates escape the reason, the inbox renders it as text, and the mail subject is application-owned. The mail sender resolves the destination by the affected user ID. Unverified CILogon contacts and pending unverified signups do not receive private mail. A verified CILogon contact receives mail only when proof matches the current contact. Existing shared account correspondence uses its stored login address. Links use deployment configuration. Without a configured public host the email gives the user navigation instructions.

Generated notices use the application database and mail transport. There are no new secrets, project files, worker queues, runtime permissions or dependencies. The screenshot evidence uses disposable account data. Email delivery is attempted after the access transaction commits. The private inbox remains available when the mail transport fails. The developer guide documents diagnosis by event ID and the limitations of resubmission. [Operating guidance](../../../dev-notes/user-notifications.md#internal-access-notices)

## Validation and verdict

Read-only inspection of the initialized Forest web container confirmed the installed Flask-Security 5.6.1 request loader and the three routes' shared inbox guard. Inspection of the pinned browser remember-cookie restoration path confirmed that it restores the session ID and invokes the same session user loader. No production accounts, mailbox contents or credentials were used for this review.

The [isolated HTTP and SMTP result](acceptance-results.json) shows three recipient inbox messages and three multipart emails across eight stages, including repeated submissions and opt-out. Both other accounts, including the acting administrator, had empty personal inboxes at every stage. The sender used the configured origin, and the synthetic markup in the removal reason remained readable as plain text. The prior inbox admission check and the new SQL privacy control have defensive regression cases. At 21:16 UTC, isolated wctl database validation passed all 94 tests in `tests/weppcloud/test_notifications.py` and `tests/weppcloud/routes/test_feature_access_routes.py` against candidate `2979f48ab`. The receipt is `6aa6641cc00d4054a6d522c8edc056bb`. Coverage includes the browser session requirement, anonymous denial and CSRF precedence, cross-account notification isolation, MIME rendering, invalid preference input, mailbox proof, constraint-failure rollback without private text in logs and SMTP failure without duplicate delivery.

**Security gate passed for local implementation.** Both medium findings are resolved. There are zero unresolved high, medium or low findings. The acceptance evidence verifies the disposable SMTP sink. Production deployment and public-relay delivery require a separate deployment operation.
