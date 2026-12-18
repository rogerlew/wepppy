# Fork admission security review

Public POST handler, high triage. Independent security reviewer, 2026-12-18 21:16:26 UTC, after checkpoint `0fe8dd686`. Pass after correction. See [correctness review](20261218_correctness_review.md) for valid states and [tracker](../tracker.md) for execution evidence.

## Findings

SEC-01 (medium, resolved). RQ reports both absent jobs and malformed hashes lacking data as NoSuchJobError. Verify a missing receipt key is truly absent. Report unverifiable records as generic conflicts, including a malformed started registry job. The two real Redis hash tests check that private record contents stay out of the response and no cleanup deletes evidence. No open findings.

## Surface checks

- Preserve source and destination access, bearer authorization, anonymous eligibility, CAPTCHA, validation and existing protected-project handling. Denied destinations do not reveal source activity. No token, credential, session or CSRF changes.
- Hold ordered source and destination submission leases through enqueue. The activity check precedes recovery writes, claims, registration, replacement and enqueue. Read started registries without cleanup. Reject activity without exposing IDs or modifying the source jobs.
- Existing project receipts, an explicitly bounded graph walk and running registries supply identity. No global job-key scan or untrusted input selects an RQ job to cancel. Empty histories and unrelated jobs permit ordinary forks.
- No new path access, process execution, permissions, queue edges, dependency, external call or deployment changes. The tests use a disposable Unix socket and temporary projects. Production rollout was outside scope.
