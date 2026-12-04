# Fork stall implementation evidence

## One-worker replay

At runtime commit `f0f09fc12`, a single real RQ 2.12.0 worker consumed three jobs using a disposable Redis instance, rsync 3.5.0 and Forest NFSv4.2. The Linux 6.8.0-146 container ran as UID 1000, GID 993. The test paused each of the first two actual receivers and injected the kernel wait classification and observation time. The supervisor read actual process counters, signaled the receiver and ran the normal RQ stop path. Both attempts entered STOPPED once despite a configured retry allowance. The third reached FINISHED. Its file bytes, private retained-data provenance and destination project identity passed readback.

The same-source/different-target conflict also passed with an inherited writer descriptor. Both integration cases passed in 35.88 seconds with no skips. The wctl receipt ID is `e00841a23eeb4c24a0aa8213d741d42e`. A separate cross-client probe verified that a surviving writer on Forest NFSv4.2 was visible through the filesystem lock on the server's local ZFS path.

## Changes driven by the replay

Killing the entire group immediately stranded a retention lease and the successors failed. Allowing normal task unwind released the lease but left the interrupted copy's rebuild marker. The final implementation signals the verified receiver first and reconciles its own marker under the original leases. Readback verifies inventory, sidecar provenance and byte hashes. Scanning failures, lost ownership and incomplete data preserve the repair obligation. The 33-case retention gate passed (receipt `1d65152ee65f4034ab71841d1f512137`).

## Release boundary

The replay used a synthetic wait signal. It did not create an actual uninterruptible kernel wait. Production uses NFSv3 and UID 1002, GID 130. Verify telemetry, cross-client exclusion, slow healthy copies and final flush under those conditions before selecting an enforcement window. A receiver still blocked after SIGKILL can outlive its worker. The pool may continue dispatch while exclusions protect the affected source and destination. An unresolved retention repair can also affect jobs using that filesystem. Host storage recovery remains a separate operational action.

The focused worker, fork, catalog, retention and request-route suite passed 315 cases with three skips (receipt `8c98117db5ee47109d3f72be9d73d665`). The dedicated export replay above ran without skips.

The signed, scoped HTTP replacement test received 409 while a surviving process held the destination writer lock. The partial file and original receipt remained intact and the route queued zero jobs. All 75 fork/archive route cases passed (receipt `dda996d6ec2b4936b2dfb041913cc7a7`).
