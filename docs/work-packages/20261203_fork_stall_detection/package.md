# Detect and fail stalled fork copies

**Implemented locally. Production qualification open.** Scoped 2026-12-04 UTC. WEPPcloud RQ maintainers own implementation and operations owns qualification on the production-equivalent NFS mount. Project owners and users waiting in the fork/archive queue are the affected stakeholders.

## Incident and scope

A production fork occupied the only fork/archive worker for 35½ hours. Six requests queued while the worker and job continued to heartbeat. Samples showed the rsync receiver waiting in NFS commit during memory reclaim, with stationary I/O. The onset and underlying storage cause remain unknown. After a host reboot a subsequent fork finished in 99 seconds. Two archive jobs failed separately with insufficient diagnostics to attribute their cause. Record recurrences with sanitized evidence in [issue #778](https://github.com/rogerlew/wepppy/issues/778).

## Proposed dispatch and failure contract

Detect a sustained, evidenced stall during the rsync phase of a fork. Fail the individual attempt, retain partial output, expose a safe reason to the authorized caller and dequeue the next task automatically. Repeat on successive stalls. A surviving writer requires bounded, explicit rejection of operations that overlap its protected paths. Independent destinations continue. The operator chose per-task failure because waiting for a storage probe or a human would allow a single copy to block the entire queue again. Retries remain explicit. Automatic host restart, automatic retries and queue-wide suspension are outside scope.

Archives, restores and fork postprocessing have different progress signals. Assess them as consumers of conflicts and as queued successors. This incident authorizes automatic stall classification only for the confirmed fork-copy path. Record evidence before extending that policy to another operation. Preserve ordinary cancellation, successful forks, profile destinations, fork options, ownership checks and the serial queue contract.

## Complexity and evidence budget

Reuse the one-worker RQ pool, its supervising worker, rsync, Linux process identity checks, existing Redis and existing run guards. Start with execution-scoped observations, a per-attempt deadline and narrow writer exclusion. Qualification must prove any proposed exclusion survives worker replacement and covers real conflicts. Adding services, queues, privileges, dependencies or host probes to dispatch requires a demonstrated acceptance failure and a separately costed decision.

Security impact is **high** because signal targeting and directory-lock release affect other jobs and projects. A dedicated [security review](artifacts/20261204_security_review.md) and [correctness review](artifacts/20261204_correctness_review.md) are required at implementation. The provisional observation and cleanup thresholds are recorded in [ADR-0166](../../adrs/ADR-0166-fork-copy-stall-detection.md). Operations must select a qualified enforcement window.

## Exit criteria

A slow healthy copy completes. Two consecutive stalled forks fail independently. An overlapping attempt fails promptly while a writer survives. A subsequent independent fork completes through the real pool and its copied content opens through the normal run reader. The partial destination, user-visible failure and terminal RQ record agree. Capture source and destination semantic readbacks, job sequence, worker replacement and redacted diagnostics on a production-equivalent mount. The disposable NFSv4.2 replay exercises real RQ, Redis, rsync and retained-data readback with an injected commit-wait label. Matching NFSv3 wait evidence and production calibration remain open.

[ExecPlan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Serial queue design](../20260803_fork_archive_serial_queue/package.md) · [Cancellation cleanup](../20260909_rq_cancel_directory_locks/package.md)
