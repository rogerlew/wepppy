# Detect stalled fork copies and keep dispatch moving

## Purpose and context

A user should see a stalled copy fail and the next independent request begin without operator action. A “workhorse” is the RQ child that executes the Python job. Its parent, the WEPPpy worker, supervises one workhorse at a time. The pool replaces a retired worker. In wepppy/rq/project_rq_fork.py, _run_rsync_with_bounded_output currently emits elapsed-time heartbeats even when a receiver makes no progress. rsync inherits the workhorse process group. In wepppy/rq/rq_worker.py, kill_horse delegates to the RQ group signal, and monitor_work_horse invokes stopped-execution cleanup before retirement. In wepppy/rq/directory_locks.py, terminate_adopted_writers can wait forever with heartbeats. Either the copy or the cleanup can occupy the sole worker.

## Progress

- [x] 2026-12-04 UTC — Captured the incident, operator decision, implementation boundaries and independent design findings.
- [x] 2026-12-04 UTC — Bind phase and signals to the workhorse process group and receiver pidfd. Verified on Forest; production service-identity calibration remains open.
- [x] 2026-12-04 UTC — Implement guarded stop, terminal outcome, bounded cleanup and owner-scoped exclusion. Replay on a disposable export stopped two attempts and produced the third destination.
- [x] Validate serial dispatch and generated artifacts on Forest NFSv4.2. [Replay and review evidence](../../artifacts/implementation_validation.md)
- [ ] Qualify enforcement on the production NFSv3 configuration.

## Milestone 1 — Observe and calibrate

Start in a task worktree. Inspect the installed RQ monitor and the production worker startup class. Evaluate the inherited RQ 2.12 maintain_heartbeats(job) hook first; preserve the upstream monitor loop. Extend existing periodic supervision with a bounded callback that still runs when the workhorse is blocked. Preserve RQ heartbeat, timeout, scheduler and webhook behavior. Record copy-phase entry/exit in the fork helper. Bind observations to the local live execution, workhorse and pinned rsync identity. Start a fresh monotonic observation window on phase entry or identity change. Discard stale observations after exit or replacement.

Sample locally attributable scan/file activity and transferred bytes. Include traversal and final flush in qualification. Verify which evidence is readable as the actual worker without extra capabilities. A single D-state observation, zero file growth, elapsed time, summary-only rsync stdout, missing telemetry or an RQ heartbeat alone cannot justify a stop. Require sustained flat attributable activity plus repeated reliable evidence of an NFS wait for the same copy. Avoid supervisor reads from the affected mount and unbounded reads of rsync output. Preserve sanitized reasons and timestamps, including last proven progress. Instrument healthy small-file, large-file, metadata-heavy and slow-flush runs before selecting thresholds. Record sample cadence, required observations, maximum detection latency and grace period in an ADR. Gate enforcement until the positive and negative cases separate under the real identity.

## Milestone 2 — Stop one execution and preserve ownership

Use the supervisor's existing RQ stop handling. Immediately before signaling, verify local worker, current job, execution identity, copy phase and live process group. Serialize decision with phase completion and stop at most once per attempt. Do not create a separate rsync session. Persist the stall reason before the stop, with attempt-scoped conditional writes; avoid stale same-job-ID stops on retries. RQ represents an intentional stop as stopped in its failed-job registry. Reconcile that terminal record with the failed destination via the existing identity-guarded receipt in wepppy/rq/project_rq.py. The killed workhorse can skip exception/finally blocks. Reconcile profile and retention claims, status events and partial output with their existing owners and recovery contracts. Present one safe, specific fork-failure reason. Keep manual stops distinguishable.

Bound waiting for both workhorse exit and adopted writer exit for this automatic stall path. Check the actual installed monitor's reap behavior. Preserve the existing supervisor subreaper, pidfd identity checks and scheduler exclusion. A pending writer must never release execution-owned locks merely because its deadline elapsed. Establish replacement-visible exclusion over the affected resource identities before any owner can die or hand off. Audit fork, archive, restore, destination replacement, cleanup and other writers sharing those resources. Identify which existing guards survive workhorse exit and which expire, and retain a per-resource obligation where needed. In fork_archive_routes.py, _prepare_requested_fork_directory can delete a destination before enqueue; cover _can_recover_fork_destination, explicit replacement and profile recovery there as well as worker entry. Protect server-resolved physical scope including overlapping aliases. Exercise Redis loss/restart and delayed old-generation cleanup. A conflicting operation must fail within a defined bound, including at admission, without holding the only worker indefinitely. Independent jobs dequeue normally. Clear exclusion only on positive evidence of exit for this execution and safe reconciliation. Document bounded handling of ambiguous identity, host reboot and stale receipts. Never infer exit from elapsed time or reuse a PID as authority. If safe handoff cannot be demonstrated within budget, record the evidence and keep enforcement disabled.

## Milestone 3 — Qualify the operator-visible result

From the repository root run:

    wctl run-pytest tests/rq/test_project_rq_fork.py tests/rq/test_directory_lock_cleanup.py tests/microservices/test_rq_engine_fork_archive_routes.py
    wctl run-pytest tests/rq/test_project_rq_fork_nfs.py
    wctl run-pytest tests --maxfail=1

Configure WEPPPY_NFS_TEST_ROOT inside the test container to a disposable directory on the qualification export. Record mount identity and skipped cases. Extend the existing tests with deterministic progress/clock inputs and real subprocess cancellation. Add a dedicated test_fork_stall_continues_dispatch_on_nfs acceptance case. Extend tests/rq/test_rq212_lifecycle.py and tests/rq/cancel_directory_lock_probe.py for real pool, pidfd and orphan behavior. Run tests/rq/test_vector_fork_retention.py and qualify with production retention enabled and evidence present. The global retention maintenance lease can survive SIGKILL. Prove the independent successor succeeds within the specified bound and obligations remain owner-safe. Use a one-worker pool, real Redis, service identity and equivalent mounts on disposable projects. Exercise two consecutive stalls, a conflicted operation while a writer remains, then a disjoint healthy fork. Record deadlines, process identities, RQ registry/receipt, partial output and dequeue times. Simulated evidence tests policy; label actual kernel-wait evidence separately. Never inject a fault into a shared production export. Compare representative source and copied files against a manifest, open a copied model artifact and load the destination project through the normal consumer. Verify query/UI failure and successful next-run views. If job wiring changes, update the dependency catalog and run the RQ graph gate.

Update the RQ response and fork run-page contracts before changing user-visible behavior. Amend the production NFS runbook to distinguish this automatic per-attempt policy from operator-led host maintenance. Review recurrence and false-stop evidence in issue 778 during the first week of an authorized rollout. Roll back new stall decisions independently while preserving outstanding writer exclusions and ordinary status handling. Never drop a pending exclusion as part of disabling detection.

## Surprises & Discoveries

A successful stop request can leave a writer alive. Existing cancellation cleanup can consume the sole worker indefinitely before the pool gets a chance to replace it. Run receipts and locks need separate reconciliation from RQ registry state.

## Decision Log

2026-12-04 UTC — The operator chose continuous dispatch and individual failure. A queue hold would repeat the user-facing outage. Scope diagnosis to evidenced fork-copy stalls and exclude only conflicting operations while writers survive.

## Outcomes & Retrospective

A whole-group stop stranded the global retention lease in the first replay. A natural unwind alone left an outstanding retention marker in the second. The implementation signals the receiver first. A completed ownership handoff lets the task validate, sync and account for verified partial contents while it still owns the leases. Unverifiable retained bytes preserve the exact-target repair obligation. A bounded group stop handles failure to unwind. Source and destination exclusions survive worker retirement. The next independent healthy fork passed a byte, provenance and detached-project readback on Forest. Production NFSv3 calibration and release remain open.
