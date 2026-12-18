# Reject forks during active source work

FORK-ACTIVE-01 covers admission at the public rq-engine fork route. A fork held a source lock while a WEPP child tried to publish completion. The parent had already finished. Protect all fork requests before any destination change. Existing queued jobs, reverse ordering, worker behavior, lock semantics inside RedisPrep, and deployment are outside this change.

Security impact is high by the public route rule. Preserve all authentication, anonymous verification, destination checks, and replacement safeguards. Require dedicated security and correctness reviews. See [tracker](tracker.md) and [plan](prompts/completed/implementation.md).

Local implementation closed 2026-12-18. The budget was one route and the existing activity helper with no new infrastructure. The [tracker](tracker.md) records the focused pass and a separate pre-existing climate test failure. No deployment or integration is claimed.
