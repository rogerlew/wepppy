# Internal access notifications and Profile

Closed locally on 2026-12-09 UTC. Deployment to wepp.cloud is pending. The account holder needs to know when access changes, why it changed, and where to complete onboarding. Administrators need to know which words will reach the recipient.

## Scope and acceptance

Implement private inbox and transactional email delivery for new Internal acknowledgments, group grants and removals. Add a Profile preference for membership messages, reorganize Profile into consistent cards, and provide a responsive contents navigation. Exercise real event transitions, repeat requests and opt-out. Retain rendered screenshots for comparison with the existing email layout and review the desktop and narrow Profile layouts.

## Security and complexity

Security impact is high because delivery exposes administrator-entered text through an external mail transport. Restrict recipients to the affected account. Use existing email, database, templates and inbox services. Require independent security and correctness reviews. Work and validation use synthetic accounts. Production deployment is a separate operation.

## Evidence

- [Desktop and mobile screenshot gallery](artifacts/visual-review.md)
- [HTTP, inbox and multipart SMTP acceptance](artifacts/acceptance.md)
- [Correctness and user experience review](artifacts/20261209_correctness_review.md)
- [Security review](artifacts/20261209_security_review.md)
- [Regression gate results and upstream comparison](artifacts/regression-gates.json)
- [Tracker](tracker.md) and [notification contract](../../schemas/user-notifications-contract.md#internal-access-events)
