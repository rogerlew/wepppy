# Fork stall detection security review

2026-12-04 UTC. Independent security reviewer inspected cancellation, process ownership, failed-fork recovery and replacement against base f3aa12f59. Impact is high. A stale writer can corrupt another project's output and a stale stop can signal the wrong execution.

| Finding | Design disposition | Implementation verification |
| --- | --- | --- |
| High — existing cancellation can hang before worker retirement | Accepted. Give detector-confirmed attempts bounded cleanup. Preserve subreaper adoption, pidfds and scheduler exclusion. | Prove a surviving descendant keeps its affected paths protected across worker replacement. Verify manual cancellation and disjoint work. |
| High — admission can delete or rename a failed fork before enqueue | Accepted. Establish execution-owned protection before stop and check it before replacement or cleanup touches paths, and again for already queued jobs. | Exercise authenticated same-target fork, profile aliases, nested scopes, a partial destination later read as a fork/archive source, and archive/restore conflicts. Compare partial bytes before/after, including concurrent admission, process/Redis restart, rollback to older receipts and delayed cleanup from an old execution. |
| Medium — stale job ID, PID reuse or telemetry denial can misdirect signals | Accepted. Validate server-derived run ownership, live execution identity, phase and pinned process identity. Unknown telemetry cannot authorize a signal or unlock. | Exercise stale retry, protected scheduler, unrelated process, missing permission and copy-completion race at production privilege level. |
| Medium — telemetry can expose private project data | Accepted. Expose stable reason codes, safe phase labels and bounded deltas. Keep raw paths, arguments, traces and filenames out of user status and public recurrence reports. | Verify end-user, operator and issue outputs with sensitive fixture names, and preserve existing authorization and error status codes. |

Release gate is open. Every finding has a design disposition. Closure requires direct valid and hostile boundary tests and independent review of the implementation. No risk acceptance or production change is recorded here.

## Implementation disposition

Review found directory traversal errors could allow a partial inventory to clear a repair marker. Strict traversal, verification of provenance against actual evidence bytes, and final readback under the original lease now protect marker clearance. All 33 focused retention tests passed. Shared-source exclusion and cross-client lock visibility passed on Forest. Release qualification on the production NFSv3 configuration remains open. [Validation evidence](implementation_validation.md)

The signed, scoped HTTP replacement test received 409 while a surviving process held the destination writer lock. The partial file and original receipt remained intact and the route queued zero jobs. All 75 fork/archive route cases passed (receipt `dda996d6ec2b4936b2dfb041913cc7a7`).
