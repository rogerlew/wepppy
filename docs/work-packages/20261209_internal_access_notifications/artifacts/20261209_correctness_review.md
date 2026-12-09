# Correctness and user experience review

Reviewed 2026-12-09 UTC by the independent correctness reviewer on `feat/internal-access-notifications`. The governing decision is the [Internal access events contract](../../../schemas/user-notifications-contract.md#internal-access-events). The review covers the administrator’s decision, the affected user’s Profile and inbox, the mail transport, and the operator’s initializer.

## User outcomes and state coverage

| Account or event state | Expected outcome | Evidence reviewed |
| --- | --- | --- |
| No preference row or a pre-migration account | Membership messages default on. Saving an opt-out preserves existing modeling preferences. | Additive migration and round-trip test in `test_user_preferences_migration.py`. |
| Existing grant or accepted statement | Repeated requests produce one audit/acceptance and one set of messages. Regrant after a removal has a distinct event ID. | Access transaction locks the account and checks existing membership or statement version. Each new receipt takes its source identity from the stored event. |
| Notifications disabled | Future additions/removals still change membership and preserve the audit reason. A new version acceptance still creates a receipt. Existing messages remain available. | Both the preference save and access mutations serialize on the affected account. |
| No eligible mailbox | The change and private inbox message commit. Mail eligibility is resolved from the affected account. | Transport reads the current account after commit and records the event key for a skipped address. |
| Stale statement, invalid group, absent session or CSRF | Existing validation rejects the request before delivering either channel. | Feature-access and preference route tests. |
| Interrupted mail service | Database work stays committed. The web response acknowledges the access mutation. Failure is reported in application logs, and an unchanged retry avoids a duplicate inbox entry. | Transport is deliberately outside the transaction. |
| Narrow or role-limited Profile | Contents includes links to visible cards. Anchor navigation reaches the same named heading. | Template uses the same labels and capability conditions for headings and navigation. |

## Findings

1. A low-severity usability issue affected the post-save confirmation. A successful preference save originally directed the user to Notifications while rendering the confirmation above the cards. The revised Profile renders the success message in the Notifications card after the redirect. The mobile checkbox also aligns with its wrapped label. Both issues are closed.
2. The command-line maintainer initializer has no incoming HTTP request. Its mail template runs application context processors that read the request path. The initial delivery implementation could therefore retain an inbox entry and silently miss its mail transport for every CLI grant. The sender now opens a request context for command-line rendering. The real CLI regression test registered a request-dependent processor, confirmed delivery to the designated synthetic account and verified repeat initialization produced no further mail. This medium finding is closed.

## Artifact evidence and verdict

The [HTTP and SMTP acceptance probe](acceptance.md) used three synthetic sessions, actual feature-access routes and a loopback SMTP receiver. The [stage results](acceptance-results.json) recorded three emails and three private notices across eight steps. The recipient’s unread count tracked visible messages. An administrator and an unrelated account saw zero private receipts. The probe decoded both MIME parts and checked the message subject, recipient, administrator reason and statement version. An unchanged retry generated no new message. The focused delivery test selection passed all ten cases, including CLI initialization, explicit mail failure and rollback on inbox failure. Its worktree runner recorded edits in progress during execution. The separate acceptance results above exercised the live application paths after the changes.

Visual review compared the [existing password-reset email](screenshots/reference-390.png) with the [grant](screenshots/added-980.png), [acceptance](screenshots/accepted-390.png) and [removal](screenshots/removed-390.png). All use the same wordmark, heading size, responsive width, margins and button treatment. The narrow removal capture clearly distinguishes the reason, literal angle brackets, the Profile action and optional notifications. The [desktop Profile](screenshots/profile-overview.png) and [mobile setting](screenshots/profile-notifications-390.png) show a consistent section hierarchy, usable focus indication and a checkbox aligned with its label. The [administrator disclosure](screenshots/admin-1366.png) appears next to the reason field. The [mobile inbox](screenshots/inbox-390.png) preserves paragraphs and links back to Profile. The [browser measurements](layout-measurements.json) cover anchor targets, sidebar placement and horizontal fit.

**Verdict:** local correctness and visual review passed with zero open high, medium or low findings. Release qualification and rollout are tracked separately. External mailbox-provider rendering and production delivery are outside the verified environment. Model/project archives are outside this account workflow.
