# ADR-0166: Detect sustained NFS commit waits during fork copying

Status: Accepted for implementation; production enforcement awaits qualification  
Date: 2026-12-03

## Context

One production fork held a serial queue for more than 35 hours. Its RQ heartbeat continued while repeated receiver samples showed stationary I/O and a kernel NFS commit wait. Each confirmed stall should end its own task and leave the queue available for independent jobs. Repeating the task against its partial destination bypasses explicit recovery admission.

## Decision

The RQ supervisor samples local procfs on its existing job-monitoring interval. The first eligible observation starts a monotonic window. Require at least three identical family samples, the same live receiver and the specific D-state wait channel `wait_on_commit`. Identity, CPU, faults and I/O counters for the three rsync processes must remain stationary. Reset on missing evidence, progress, a different wait, or any sampling gap exceeding three quarters of the configured window. Recheck evidence under the copy-phase lock immediately before signaling. A single kernel snapshot is insufficient.

Observation defaults to 600 seconds as a candidate for measuring healthy and stalled work. Enforcement requires an explicitly supplied integer of at least 60 seconds. The floor permits at least three samples at a typical 30-second RQ cadence; longer monitoring intervals also require a sufficiently long window. Three samples protect against one delayed heartbeat. The gap limit tolerates ordinary scheduling jitter while discarding a long unobserved interval. No production stall distribution or NFSv3 false-positive rate has been established.

On a confirmed enforced stall, persist the decision and signal the pinned receiver. Allow one RQ monitoring interval for the task to unwind retention and lifecycle guards. If necessary, issue RQ's process-group stop and allow one additional interval before retiring a supervisor with a residual workhorse. The deadline also bounds waiting for adopted children. Preserve exclusions across replacement. RQ records a stopped job with a failed fork destination. The queue continues and retry requires a fresh authorized request.

## Decision provenance

The WEPPcloud operator chose per-task failure, continuous dispatch and explicit retry in the Dec 3 Pacific incident discussion and issue 778. Codex implemented the mechanism and selected provisional observation parameters. Production threshold selection belongs to operations after qualification.

## Rationale and alternatives

A whole-job timeout measures age without observing copying. An rsync transport timeout cannot bound an NFS commit wait. Killing the whole process group immediately stranded a global retention lease in a disposable queue replay and caused the following independent fork to fail. Signaling the verified receiver first gives the original owner a chance to release its leases. Automatic reboot would interrupt unrelated host services.

## Evidence and rollback

Record calibration and replay evidence in the [implementation package](../work-packages/20261203_fork_stall_detection/tracker.md). Disable new stop decisions by setting the worker mode to observe or off and applying through the normal worker configuration workflow. Keep writer-aware admission in place until all outstanding writers have exited. A pending retention obligation requires its existing exact-target repair. Health checks, forced resets and mount changes are operator actions.
