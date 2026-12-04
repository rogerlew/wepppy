# Fork stall detection correctness review

2026-12-04 UTC. Independent RQ reviewer and test guardian examined the design against base f3aa12f59. This is design review evidence. Behavior and deployment acceptance are open.

| Finding | Disposition and required proof |
| --- | --- |
| High — intentional RQ stop leaves the fork's exception/finally path unexecuted | Accepted. Preserve native STOPPED in FailedJobRegistry, suppress automatic retry, conditionally reconcile destination failure, stopped callbacks, profile state and caller-visible reason. Compare with operator cancellation and stale receipts. |
| High — adopted writer cleanup can heartbeat forever before worker retirement | Accepted. Budget the automatic stop only. Exercise two stalls and a surviving writer in a real single-worker pool. Retain ordinary manual cancellation behavior. |
| High — a killed fork can leave a global retention lease and rebuild obligation | Accepted. Qualify with retention configured and actual evidence. Prove an independent fork produces usable output within the recorded acceptance bound. Preserve ownership and reconciliation. If group stop cannot meet acceptance, evaluate terminating the identified rsync family while the responsive workhorse unwinds existing context managers, with evidence and cost recorded first. |
| Medium — timer, stdout and byte-only heuristics can fail valid forks | Accepted. Sample phase and identity with a monotonic clock, exercise transient waits, idle counters during traversal, final flush, missing signals and phase transitions. Bound reporting and keep it off the NFS control path. |
| Medium — existing NFS test covers quarantine only | Accepted. Add an explicit non-skipped disposable NFS qualification case and semantic readback of copied data, downstream consumer and destination identity. Record which wait signals are injected and which are witnessed in-kernel. |
| Medium — shared queue includes different work | Scoped. Verify healthy archive/restore and manual stop as unaffected peers and overlapping operations as conflict cases. Archive diagnostics have a distinct, unproven cause. |

Valid states include new and existing destinations, empty and populated runs, optional/legacy metadata, sensitive evidence, profiles, copy exclusions and undisturbify forks. Include missing telemetry, failure after copy, explicit replacement, conflicting aliases, two distinct stalled attempts, and stale state from an earlier execution. Test content, access outcomes and copy options through normal entry points. Gate remains open pending implementation and production-equivalent evidence.

## Implementation disposition

The implementation review identified a sample-to-signal race, incomplete guard coverage for shared sources and an abandoned global retention lease. The worker now rechecks live counters with phase ownership, guards both paths and signals the receiver before escalating. Real serial dispatch and destination readback passed on Forest. Release qualification on the production NFSv3 configuration remains open. [Validation evidence](implementation_validation.md)
