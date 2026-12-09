# Internal access notifications and Profile

Users should learn about access changes in their private inbox and through account email. Profile should make it easy to manage membership messages and find account settings on a phone or desktop.

## Progress

- [x] 2026-12-09 UTC. Review the Profile, inbox and mail paths and record the event contract.
- [x] 2026-12-09 UTC. Implement event delivery, preference storage, admin disclosure and layouts.
- [x] 2026-12-09 UTC. Verified eight HTTP/SMTP transitions and 24 viewport checks with 16 retained screenshots.
- [x] 2026-12-09 UTC. Retained independent correctness and security reviews, the focused test receipt, and the upstream comparison.

## Context and milestones

Start from the shared transactional email theme in upstream revision a0786bec3. In wepppy/weppcloud, the utils/feature_access_store.py transaction owns membership and acknowledgment changes, notifications/ owns the private inbox, and routes/user.py and templates/user/ own Profile. First write the notification contract. Then connect actual changes to the existing delivery paths, and add an account preference with an enabled default for existing and new accounts. Preserve existing preferences and account authorization. Show the disclosure alongside the administrator’s reason before submission.

Group profile controls into semantic cards with a matching contents list. Use the existing transactional email shell and render the actual HTML and text templates. Compare with a current account email and capture desktop and mobile results using synthetic data. Exercise first and repeated events, opt-out, user isolation, recipient resolution, transport failure and preference persistence. Run targeted wctl run-pytest, wctl run-npm lint and test, documentation lint and the repository pytest gate. Record outstanding blockers precisely. Rollback uses the previous application with the additive schema retained.

## Surprises & Discoveries

The shared transactional email theme was merged earlier on December 9. The task branch includes that revision. Browser review found that the saved preference message needed to sit within the anchored Notifications card. The independent review also found a request-context dependency in CLI email rendering.

## Decision Log

2026-12-09 UTC. One opt-out covers both delivery channels for group additions and removals. Acknowledgment is a separate account receipt. Repeated unchanged actions and historical events generate no new communication.

## Outcomes & Retrospective

The three events reached the intended private inbox and local SMTP receiver, with no duplicate notices. The independent correctness and security reviews closed their findings. The isolated feature gate passed 576 tests, the frontend suite passed, and documentation lint passed. The repository-wide gate is red. The candidate and upstream both fail the same unrelated batch-deletion catalog-lock assertion. The serial run was stopped once that failure was confirmed. See the [gate results](../../artifacts/regression-gates.json). Production deployment remains pending.
