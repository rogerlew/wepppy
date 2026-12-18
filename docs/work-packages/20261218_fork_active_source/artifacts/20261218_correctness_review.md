# Fork admission correctness and user experience

The independent correctness reviewer verified changes after checkpoint `0fe8dd686` on 2026-12-18 at 21:16:30 UTC. Pass after fixes. The integrator records execution evidence in the [tracker](../tracker.md). See also [security review](20261218_security_review.md).

## Failure class and scope

The original source admission path assumed a finished orchestrator meant the project could be copied. On wepp1 a fork held the source lifecycle lock when a running hillslope child attempted to timestamp completion. The user needs a refusal before copying and an ordinary retry afterward. The shared fork POST serves the console, anonymous CAPTCHA submissions, authenticated sessions and API callers. Generated, named and profile targets and every option use the same check. A skip-output request reproduced admission of a fork under active work before the fix.

The previous single-input checks already protected this case. Preserve those stricter checks. Archive, restore and input builds retain their admission rules and share the corrected receipt read. No worker, queue edge or model artifact changes. Work submitted after an accepted fork remains outside this one-way check. No production replay.

## Valid states and user-facing outcomes

| State | Required result and evidence |
| --- | --- |
| No history, empty or expired receipts | Permit normal admission. Existing route cases and the expired receipt case cover this. |
| Recorded activity | Reject queued builds, scheduled tasks, archive, fork or running child under a finished parent. Test the HTTP response and receipt, queue, destination and job state directly. |
| Unrecorded activity | Inspect running jobs. Test a real worker with and without matching run metadata. Cover legacy positional jobs, both fork arguments, migrations and unrelated batch names. |
| Finished child, canceled job or failed tree with only deferred work | Allow ordinary retry. Preserve deferred jobs. Single-input projects keep the stronger exclusion. |
| Malformed live hash or forbidden destination | Reject without job details or writes. Destination authorization precedes activity checks. |

The expected HTTP 409 message follows “Active source projects” in docs/schemas/rq-response-contract.md and docs/ui-docs/contracts/fork-console-contract.md. Unverifiable state is exceptional. The existing console displays the message and restores the submission button. Page rendering is unchanged. The review covered option-independent ordering, with representative requests and existing option tests. No claim of testing every permutation in a browser.

## Findings and evidence

A medium race paired a refreshed terminal status with stale child metadata. Read both from the fetched job. A low identity issue could match a batch name to an unrelated project. Prefer explicit project identity and use positional conventions for legacy jobs. Both resolved on re-review. The integration tests use the existing disposable RQ lifecycle fixture, actual RedisPrep snapshots, source and destination leases, RQ registries and a worker. A job ID in the response alone is insufficient. Tests check that a rejected request leaves work running and retry enqueues after completion. No new generated model files are expected at this boundary.
