# UI RCDS NFS vs Dev NFS: Delete/Recreate Benchmark

This note captures `tools/benchmark_nfs_delete.py` results for a metadata-heavy workload (many small files), used to approximate UI RCDS run-tree cleanup pain (create/unlink/rmdir + `fsync` pressure).

## Workload

Defaults (as-run in the captured outputs):

- Tree shape: `--dir-width=5 --dir-depth=2` → `31` directories total (`dirs=30` excludes the root)
- Files: `--files-per-dir=100` → `3100` files total
- File size: `--file-size=4096` → `12.11 MiB` total payload (`3100 * 4096`)
- Flush flags: `--fsync-files --fsync-dirs --sync`

Timings:

- `create_s`: initial create pass (no fsync)
- `delete_s`: delete the tree (`shutil.rmtree`)
- `rewrite_s`: recreate the tree (with `--fsync-*` behavior)
- `sync_s`: `os.sync` wall time (system-wide flush; very sensitive to unrelated IO)

## Results

### Production (WEPPcloud, historical baseline)

Captured output (all flush options enabled):

```
delete_benchmark_results
root=/geodata/wc1/benchmarks/delete-test files=3100 dirs=30 size_mb=12.11 create_s=30.376 delete_s=4.980 rewrite_s=34.456 sync_s=1.235
root=/tmp/delete-test files=3100 dirs=30 size_mb=12.11 create_s=0.675 delete_s=0.090 rewrite_s=6.749 sync_s=0.906
```

### Dev host NFS (forest.local, `/wc1`)

Mount (forest.local snapshot):

```
10.0.0.2:/ on /wc1 type nfs4 (rw,noatime,vers=4.2,rsize=32768,wsize=32768,...,soft,...)
```

Rerun output (2026-01-31, all flush options enabled):

```
delete_benchmark_results
- root=/wc1/benchmarks/delete-test files=3100 dirs=30 size_mb=12.11 create_s=6.185 delete_s=1.331 rewrite_s=4.742 sync_s=0.136
- root=/tmp/delete-test files=3100 dirs=30 size_mb=12.11 create_s=0.576 delete_s=0.095 rewrite_s=4.077 sync_s=0.069
```

### WEPP2 (production NAS remounted as NFSv4.2)

Mount (wepp2.tail305ec9.ts.net):

```
nas.rocket.net:/wepp on /geodata type nfs4 (rw,noatime,vers=4.2,rsize=32768,wsize=32768,...,soft,...)
```

Rerun output (2026-01-31, all flush options enabled):

```
delete_benchmark_results
- root=/geodata/wc1/benchmarks/delete-test files=3100 dirs=30 size_mb=12.11 create_s=27.340 delete_s=2.755 rewrite_s=26.364 sync_s=0.004
- root=/tmp/delete-test files=3100 dirs=30 size_mb=12.11 create_s=0.461 delete_s=0.082 rewrite_s=4.847 sync_s=0.003
```

### Home-lab `hpc-nfs` local ZFS backend

The canonical benchmark was run directly on the home-lab NFS server (`hpc`,
also referred to operationally as `hpc-nfs`) on 2026-08-21 UTC. The ZFS target
was `/tank/kubernetes/benchmarks/delete-test-20260821T0233Z`; `/tmp` provided
the same-host comparison. All flush options were enabled.

```text
delete_benchmark_results
- root=/tank/kubernetes/benchmarks/delete-test-20260821T0233Z files=3100 dirs=30 size_mb=12.11 create_s=0.372 delete_s=0.075 rewrite_s=0.381 sync_s=0.013
- root=/tmp/delete-test-20260821T0233Z files=3100 dirs=30 size_mb=12.11 create_s=0.230 delete_s=0.018 rewrite_s=0.238 sync_s=0.004
```

The server was effectively idle during the run. Its active NFS-facing
interface was `eno1` at `10.20.0.40/24`, negotiated at `1000 Mb/s`; the two
other server interfaces (`ens5f0` and `ens5f1`) were down with no carrier. Both
benchmark trees were removed successfully after the run.

This is a local ZFS-backend floor, not an NFS client benchmark: because the
script ran on the server, these timings exclude the NFS protocol, client mount
behavior, and 1 GbE network path. A cluster-client run against an exported
path is required to characterize the end-to-end Kubernetes NFS experience.

### I-CREWS wpc1 RAIDZ2 and wpc2 NFS client (2026-10-14)

Ran the unchanged canonical helper with `--fsync-files --fsync-dirs --sync`,
default 3100 files/31 directories/4 KiB payload, as `roger` (UID 1002). Three
sequential repetitions per host used fresh scratch roots, with `/tmp` tested
after each storage path. All scratch roots were removed and cleanup verified.

Server: wpc1, eight 22 TB WD SATA HDDs in one RAIDZ2 vdev, no separate log or
special vdev; Ubuntu 26.04.1, OpenZFS 2.4.1, 256 GiB RAM. Dedicated dataset
`tank/nfs-benchmark` at `/wc1/nfs-benchmark`: lz4, recordsize 128K, sync=standard,
1 TiB quota. Both hosts' `/tmp` paths are NVMe-backed XFS.

Client: wpc2, `/mnt/wpc1-benchmark`, NFSv4.2/TCP, hard, rsize/wsize 1 MiB,
default single connection. Export is sync/root_squash, restricted to wpc2's
172.27.192.245 address; server listens at 172.27.192.244:2049. Existing campus
10G interfaces, MTU 1500; secondary NICs disconnected. No tuning during runs.

Median seconds across three repetitions:

| Path | Create | Delete | Fsynced rewrite | Sync |
| --- | ---: | ---: | ---: | ---: |
| wpc1 local ZFS | 0.193 | 0.076 | 57.243 | 0.002 |
| wpc1 local /tmp | 0.198 | 0.071 | 0.744 | 0.028 |
| wpc2 NFS to wpc1 | 138.225 | 45.129 | 128.910 | 0.001 |
| wpc2 local /tmp | 0.240 | 0.069 | 0.821 | 0.002 |

ZFS fsynced rewrites ranged 56.569–62.098 s; NFS rewrites 128.593–132.845 s.
Compared with the historical production baseline above, the NFS median is about
4.6x slower creating, 9.1x slower deleting and 3.7x slower rewriting. These are
cross-environment comparisons, not a controlled attribution to one setting.

The local ZFS fsync cost shows a backend stable-write latency component before
NFS overhead. A live NFS interval showed millisecond-scale write RPC latency;
client counters showed no retransmissions during the run. Initial create lacks
explicit fsync, but synchronous NFS export semantics differ from buffered local
creation. Fast local buffered create/delete does not establish fast durable NFS
metadata operations. Do not infer bulk throughput from these compressible small
files or treat system-wide `sync_s` as a per-filesystem metric.

This first pass retained standard/sync as its baseline. The later operator-
authorized hypothesis tests below explicitly compare acknowledgment policies
on generated data. No hardware change is selected by the initial comparison;
final run-data policy remains a separate decision.

Raw samples, source hash and configuration are retained in the private
`weppcloud-deployments` repository under
`docs/work-packages/20261014-nfs-benchmark/artifacts/metadata-baseline.txt` and
`hosts/icrews/nfs-benchmark.md`. Source helper SHA256:
`4f2b275d6e55871d4a5c47c35e6e6b419dbf8b6296015a66feac013e6a305982`.

### Forest/forest1 durability inspection (2026-10-14)

Read-only inspection found a material mismatch with the I-CREWS benchmark:

| Setting | forest1 serving forest | wpc1 serving wpc2 |
| --- | --- | --- |
| Data pool | zfs_pool0, four approximately 2 TB HDDs, RAIDZ1 | tank, eight 22 TB HDDs, RAIDZ2 |
| Separate log/special vdev | None | None |
| ZFS sync | disabled (local property) | standard |
| Export durability | async in /etc/exports and active /var/lib/nfs/etab | sync |
| Export root mapping | no_root_squash | root_squash |
| Client | NFSv4.2, soft, 32 KiB rsize/wsize | NFSv4.2, hard, 1 MiB rsize/wsize |
| Measured ping | 0.277 ms mean, three packets | Earlier 0.529 ms mean, three packets |

forest1 pool was ONLINE with zero errors, 82% allocated, and a clean October 11
scrub. Physical models reported Hitachi HUA72302 (three) and ST2000DM001-9YN1
(one); Samsung SSD 850 hosts the OS and is not a log vdev. recordsize=128K,
compression=on, logbias=latency, atime=on. OpenZFS userland 2.2.2-0ubuntu9.5,
module 2.2.2-0ubuntu9.4; Ubuntu 24.04.4. Server 10.0.0.2 on enp131s0f0 reports
10 Gb/s full duplex; forest routes directly from 10.0.0.1 on ens5f0.

The export permits both 10.0.0.0/24 and 192.168.1.0/24. The active export table
confirms async/no_root_squash. Noninteractive sudo was unavailable; no privilege
workaround, disk-cache change, service change or new benchmark was attempted.
Drive write-cache/flush policy was not verified.

**Interpretation correction:** current forest does not provide the same fsync
semantics as wpc1. ZFS sync=disabled ignores synchronous-write requests; the
async export is another durability difference. The earlier 22–34x timing ratios
remain arithmetic comparisons of recorded runs, but do not establish equivalent-
durability performance or prove a network/hardware disadvantage. This inspection
establishes current settings, not what was configured at the January benchmark.
A contemporaneous test with matched durability is needed to quantify attribution.

References: [OpenZFS sync property](https://openzfs.github.io/openzfs-docs/man/master/7/zfsprops.7.html#sync)
and [NFS exports](https://www.man7.org/linux/man-pages/man5/exports.5.html).

### I-CREWS controlled hypothesis tests (2026-10-14)

Roger selected forest/forest1 as the preferred operational reference: forest's
sync-disabled configuration has not been problematic in his experience, whereas
wepp1/2/3 NFS latency and reliability have been highly problematic. A separate
work package tested which settings explain the performance gap, without changing
forest, production hosts, pool topology or network.

Same canonical tool/flush flags and three samples per case, on the disposable
benchmark dataset. The standard/sync row reuses the preceding same-day control;
new cases were sequential, not randomized. Median seconds:

| ZFS sync | NFS export | Create | Delete | Rewrite |
| --- | --- | ---: | ---: | ---: |
| standard | sync | 138.225 | 45.129 | 128.910 |
| disabled | sync | 4.434 | 2.341 | 4.652 |
| standard | async | 5.848 | 2.119 | 5.028 |
| disabled | async | 5.352 | 2.809 | 5.485 |

Local ZFS rewrite fell from 57.243 s to 0.187 s with sync disabled. Either
acknowledgment-layer change brought NFS into the historical forest range on
unchanged I-CREWS hardware and network. The effects are not additive; both
settings affect whether an operation waits for stable storage. Thus the initial
22–34x forest comparison does not establish a RAIDZ2 or campus-network defect.

On disabled/async, 32 KiB client request sizes gave a 4.250 s median rewrite
versus 5.485 s at 1 MiB; this smaller, order-sensitive difference needs crossover
and bulk-I/O validation before adoption. nconnect=4 gave 6.184 s and did not
help the serial workload. Hard mounts and root squash were retained throughout.

Updated ranking: (1) ZFS acknowledgment behavior, (2) NFS export acknowledgment
behavior, (3) HDD stable-write cost when required, (4) secondary client knobs,
(5) topology/RTT, (6) controller/JBOD fault or inefficiency. First two strongly
supported and interacting; layout-specific cost and controller flush behavior
remain unisolated. No evidence requires reformatting the pool or adding hardware
to attain forest-like metadata performance. Twenty LAN pings averaged 0.427 ms
with no loss; all 223 selected NIC error/drop/pause counters per host were zero;
controller/CacheVault Optimal, all eight disks' native error counts zero.

All 18 new trials cleaned their scratch roots. Original standard/sync and client
automount/1 MiB/single connection restored; parent datasets untouched, pool healthy,
101 retained checksums passed on both hosts. Final client counters: 672644 calls,
zero retransmissions. These tests establish metadata performance, not crash
behavior or long-term application reliability. Run-data policy is an explicit
next adoption decision; database/queue-state policy is separate.

Reproducible runner and evidence are in private `weppcloud-deployments`:
`tools/nfs-hypotheses.py` and
`docs/work-packages/20261014-nfs-hypotheses/artifacts/`.

## Comparison (baseline production / forest.local dev)

Ratios (production time ÷ forest.local time):

- NFS `create_s`: `30.376 / 6.185` = `4.9x`
- NFS `delete_s`: `4.980 / 1.331` = `3.7x`
- NFS `rewrite_s`: `34.456 / 4.742` = `7.3x`
- NFS `sync_s`: `1.235 / 0.136` = `9.1x` (not stable; `os.sync` is system-wide)
- `/tmp create_s`: `0.675 / 0.576` = `1.2x`
- `/tmp delete_s`: `0.090 / 0.095` = `0.9x` (effectively the same)
- `/tmp rewrite_s`: `6.749 / 4.077` = `1.7x`
- `/tmp sync_s`: `0.906 / 0.069` = `13.1x` (not stable; `os.sync` is system-wide)

## Comparison (baseline production / wepp2 NFSv4.2 remount)

Ratios (production time ÷ wepp2 time):

- NFS `create_s`: `30.376 / 27.340` = `1.1x`
- NFS `delete_s`: `4.980 / 2.755` = `1.8x`
- NFS `rewrite_s`: `34.456 / 26.364` = `1.3x`
- NFS `sync_s`: `1.235 / 0.004` = `308.8x` (not stable; `os.sync` is system-wide)
- `/tmp create_s`: `0.675 / 0.461` = `1.5x`
- `/tmp delete_s`: `0.090 / 0.082` = `1.1x`
- `/tmp rewrite_s`: `6.749 / 4.847` = `1.4x`
- `/tmp sync_s`: `0.906 / 0.003` = `302.0x` (not stable; `os.sync` is system-wide)

## Notes / Takeaways

- This benchmark is dominated by metadata ops and stable-write latency (especially with `--fsync-files` / `--fsync-dirs`), not bandwidth; a fast link does not guarantee good small-file performance.
- Treat `sync_s` as a “system dirtiness / background IO” indicator, not a per-path metric.
- For a heavier profile, bump `--files-per-dir` and/or `--dir-depth` (expect NFS to degrade faster than local FS).

## WA-117 read-path comparison (2026-09-11)

A read-only comparison exercised the six hillslope interchange input families
on their native client paths: a Dell Kubernetes batch-worker pod reading HPC
NFS and `wepp1` reading the legacy NAS. The openwepp corpus contained 7,146
files and 21.49 GB; legacy contained 7,140 files and 21.13 GB. This 1.7% byte
difference is too small to explain the historical 2.2x interchange gap.

| Phase | Dell to HPC NFS | wepp1 to legacy NFS |
| --- | ---: | ---: |
| Stat all files | 2.375 s | 2.601 s |
| Open/close all files | 2.479 s | 8.500 s |
| First full read | 435.461 s (47.1 MiB/s) | 787.019 s (25.6 MiB/s) |
| Second full read | 162.245 s (126.3 MiB/s) | 14.099 s (1,429.3 MiB/s) |

The Dell path was faster for metadata and first reads. Generic HPC NFS latency
therefore does not explain why historical openwepp hillslope interchange was
slower. The important difference was cache retention. `wepp1` had 251 GiB RAM
with 218 GiB in buffer/cache and served the second corpus pass almost entirely
from client page cache. The Dell worker pod has a 12 GiB cgroup limit, smaller
than the 21.49 GB corpus, and its second pass still generated substantial NFS
traffic.

Mount-stat deltas support that interpretation. The Dell probe received about
36.96 GB across 46,032 NFS READ calls over two logical 21.49 GB passes, whereas
wepp1 received about 21.29 GB across 329,540 READ calls over two logical
21.13 GB passes. Thus nearly all of wepp1's second pass was cached, while the
Dell had to reread much of its corpus. The READ-call difference also reflects
the negotiated read sizes: 1 MiB on the Dell mount and 64 KiB on wepp1.

This study changes the leading explanation for the historical result. Legacy
WEPP wrote the hillslope files into a large host page cache and then the serial
interchange reader immediately consumed that warm corpus. The 12 GiB openwepp
worker cannot retain the complete output corpus, so interchange rereads evicted
data over NFS. Bounded native concurrency may overlap that latency, but should
be evaluated as an optimization rather than as the explanation for the
original deployment difference. Full method and limitations are retained in
the [work package](../work-packages/20260911_wa117_nfs_client_comparison/package.md).

## Current RCDS WEPP1-to-NAS link (2026-08-20)

The RCDS physical path between WEPP1 and the production NAS must now be treated
as **1 GbE**, not 10 GbE. RCDS replaced the former 10 GbE switch in the recent
past and the replacement left this NFS path at 1 GbE. Any earlier description
of WEPP1 having a 10 GbE connection to the NAS is historical and no longer
describes the effective physical topology.

Checks from `wepp1` confirmed that:

- `/geodata` is mounted from `nas.rocket.net:/wepp` using NFSv4.2;
- `nas.rocket.net` resolved to `192.168.100.102` during the check; and
- traffic to that address routes through `ens192` from `192.168.100.237`.

The WEPP1 guest reports `ens192` as `10000 Mb/s`, but WEPP1 is a VMware virtual
machine and that value is the virtual NIC link rate. It does not reveal the
physical switch-port rate or prove 10 GbE end-to-end connectivity to the NAS.
The guest observation is therefore compatible with, and must not override,
the current 1 GbE physical-path inventory. A switch-side port inspection or a
controlled end-to-end throughput test would be needed to independently measure
the physical bottleneck from inside RCDS infrastructure.

## Production Incident: Stale NFS Handle During WEPP Watershed Close (2026-04-27)

On `wepp1`, run `mercuric-subcontract` failed twice in `run_watershed_rq` while closing the WEPP watershed stderr log under the NAS-backed NFS run tree:

- Run path: `/geodata/wc1/runs/me/mercuric-subcontract` (container view: `/wc1/runs/me/mercuric-subcontract`)
- Jobs:
  - `b38b79f9-9c58-46f5-afbd-88b62556d1aa`, ended `2026-04-27T03:41:44.805222Z`
  - `11b73429-1a89-4806-b473-12bf76b42b68`, ended `2026-04-27T03:54:37.268268Z`
- Worker for both failures: `a2290e07bf15407c9ad5c12b558a94f6`
- Traceback endpoint: `wepp_runner/wepp_runner.py:958`, `_log.close()`
- Error: `OSError: [Errno 116] Stale file handle`

The first failed job's `pw0.err` existed and ended with `WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY`, so the immediate failure signature was filesystem/log-close related, not a WEPP model computation failure. Kernel logs in the same window showed NFS write anomalies:

```text
Apr 26 20:41:24 wepp1 kernel: NFS: Server wrote zero bytes, expected 65536.
Apr 26 20:51:28 wepp1 kernel: NFS: Server wrote zero bytes, expected 65536.
```

Operational takeaway: classify this signature as an infrastructure/NFS interruption unless additional model evidence says otherwise. Check Redis/RQ `exc_info` or `meta["exc_string"]`, run-scoped `exceptions.log` and `rq.log`, and host kernel logs before requeueing. In this run, a later post-processing job (`8617c691-8e7b-4707-8dcf-2e298370e35b`) failed separately because `/wc1/runs/me/mercuric-subcontract/dem/wbt/subwta.tif` was missing, so post-processing requeue would need the missing WBT raster restored or regenerated first.

## Production Incident: Archive Worker Blocked in NFS RPC Wait (2026-08-02)

On `wepp1`, archive job `7495a2a5-a651-4e8d-ae82-377b52f1e5fb`
for run `strategic-eloquence` remained in RQ `started` state for more than five
hours. At `2026-08-02T12:23:41-07:00` (`19:23:41Z`), the job had no traceback
and its RQ heartbeat was current, but the child process had been blocked for
approximately five hours:

```text
PID      STAT  ELAPSED   WCHAN
1193073 D     05:10:48  rpc_wait_bit_killable
```

The run root itself still answered `stat`, while a recursive `du` traversal
blocked. The production mount was:

```text
nas.rocket.net:/wepp on /geodata type nfs4
vers=4.2,hard,proto=tcp,timeo=600,retrans=2,rsize=65536,wsize=65536
```

This signature means the job is alive from RQ's perspective but its executing
process is blocked inside the kernel waiting for an NFS RPC. The worker parent
can continue refreshing the RQ heartbeat, so heartbeat freshness alone does not
prove application progress. A `D`-state process on a hard NFS mount may not
respond to cancellation or signals until the RPC returns; the worker slot can
therefore remain pinned indefinitely.

Classify this first as an NFS client/server/storage-path incident, not an
archive application hang. It does not by itself prove that the entire NAS is
down: a root `stat` can succeed while traversal of one directory or inode
blocks. Plausible underlying causes include NAS pool latency or saturation,
NFS server-thread exhaustion, packet loss or a broken TCP session, and a
pathological directory/inode, server-side lock, snapshot, or filesystem
operation.

Minimum read-only triage on the production host:

```bash
date --iso-8601=seconds
docker exec docker-rq-worker-1 \
  ps -eo pid,ppid,stat,etime,wchan:28,cmd
findmnt -T /geodata/wc1 -o TARGET,SOURCE,FSTYPE,OPTIONS
timeout 5 stat /geodata/wc1/runs/<prefix>/<runid>
timeout 10 du -sh /geodata/wc1/runs/<prefix>/<runid>
nfsstat -m
dmesg --ctime | grep -iE 'nfs|rpc|not responding|server.*ok'
```

Pull Redis/RQ status, `last_heartbeat`, `exc_info`, worker name, and child PID as
usual, but correlate them with process `STAT` and `WCHAN`. If the child is in
`D` state with an NFS/RPC wait channel, do not assume that cancel, `SIGTERM`, or
worker restart will immediately release it. If the exact wait channel is
`rpc_wait_bit_killable`, an exact-child `SIGKILL` is a supported first recovery
attempt after evidence capture and queue fencing. Confirm that the process
actually exits, then reconcile RQ state and partial output before dispatch
resumes. Avoid stack-wide restarts: they do not diagnose the blocked RPC and
can strand additional work.

### Automatic fork-copy stall handling

The fork worker accepts `WEPP_FORK_STALL_MODE=observe|enforce|off` in its service environment. Observe is the default. On the existing RQ heartbeat cadence the supervisor samples its local rsync family. A warning identifies a sustained NFS commit wait; DEBUG logs distinguish observable copy activity, unavailable samples, and time since observed progress. The heuristic covers the destination receiver in the three-process local rsync topology. Restricted procfs visibility, an unknown wait or an unmanaged copy cannot authorize a stop.

Before selecting enforcement, qualify on a disposable project under the worker's actual UID, mount and NFS options. Confirm the service can read the receiver's wait channel and I/O, and that the write lock held by rsync excludes a replacement from every client. Measure healthy large-file, small-file and final flush intervals. Set `WEPP_FORK_STALL_SECONDS` explicitly to the qualified duration (minimum 60). Review the first week of observed and enforced events. [Threshold decision](../adrs/ADR-0166-fork-copy-stall-detection.md)

An automatic stop records `fork_copy_stalled`, signals the receiver, then escalates to the job process group if the task cannot unwind. Each task has one attempt. Inspect job metadata for the execution ID, phase, sample count, stationary duration and confirmed stop. Independent jobs dequeue automatically. An overlapping fork/archive operation may encounter a writer conflict. A forced stop can also leave a retention lease or repair obligation; retain the exact-target accounting and authorized replacement path. Record the sequence in [issue 778](https://github.com/rogerlew/wepppy/issues/778).

To rollback enforcement, configure observe or off for newly started workers. Keep guard-aware admission and worker code on every participant while a residual writer may exist. Never unlink the coordination lock files. The manual procedure below covers an operator-led intervention on a troubled host.

### D-State Recovery and Mitigation Options

RQ timeout, ordinary cancellation, `SIGTERM`, and container restart are not
sufficient recovery controls for a task blocked in the kernel NFS client. The
exact wait path matters: `rpc_wait_bit_killable` uses a killable kernel wait,
so `SIGKILL` can interrupt it on modern Linux, while another D-state path may
remain uninterruptible. Use this ordered response:

1. Fence the `fork-archive` queue before recovery. Stop new dispatch without
   starting a replacement consumer; an old process that later resumes must not
   overlap a new filesystem operation.
2. Capture the job ID, RQ worker and child PID, process tree, `STAT`, `WCHAN`,
   `/proc/<pid>/stack`, mount options, kernel messages, and partial output.
   Preserve `/proc/self/mountstats` for a later delta and collect
   `mountstats -x` plus a bounded `mountstats iostat` sample. The full kernel
   stack distinguishes a wire RPC wait from NFSv4 state recovery or serialized
   OPEN/CLOSE work; `WCHAN` alone does not identify the root cause.
3. If the exact blocked child is in `rpc_wait_bit_killable`, send `SIGKILL` to
   that PID and poll for actual exit. Do not equate successful signal delivery
   with termination. If it exits, reconcile the RQ terminal state, fork/archive
   markers, and any partial destination or archive before resuming dispatch.
4. If the child survives or the problem recurs, restore and investigate the
   client-to-NAS path. Correlate client and NAS timestamps; inspect NIC errors,
   drops, TCP retransmissions, MTU, bonding/LACP, switch/firewall counters, NAS
   server threads, pool latency/capacity, filesystem events, and NFS service
   logs. Capture narrowly filtered NFS traffic simultaneously at the client and
   NAS when the vendor can support that collection.
5. Record client kernel, OS, `nfs-utils`, negotiated NFS minor version, pNFS
   state, and NAS model/firmware. Check for a matching client or vendor defect
   before changing NFS version, pNFS, transport, or mount behavior. A vmcore is
   an escalation artifact when a kernel defect is suspected, not the first
   diagnostic step.
6. If service cannot recover, schedule a host maintenance window. Drain every
   other NFS user and verify no valuable writes are in flight before considering
   forced unmount/remount. `umount -f` is NFS-aware but may still hang and can
   lose data. Use the canonical absolute mount path so `umount` does not trigger
   additional blocking `stat` or `readlink` calls. A lazy unmount detaches the
   namespace without releasing existing references; upstream guidance expects
   a reboot soon after using it.
7. Treat host reboot as the final client recovery, not a guaranteed graceful
   action: shutdown itself can hang on a hard NFS mount with active I/O. A
   dedicated worker host or VM should therefore have a tested out-of-band
   fencing/reset path.

Preventive and architectural options, in preferred order:

- Keep the proposed one-worker queue and add an external watchdog that checks
  queue depth, worker count, child `STAT`/`WCHAN`, elapsed time, and real copy or
  archive progress. On a sustained D-state signal, fence dispatch, capture the
  kernel stack and mount-statistics delta, and alert; do not rely on the RQ
  heartbeat.
- Give this worker a smaller failure domain. A dedicated host or VM with its
  own NFS client mount lets operators reboot or remount that client without
  disrupting the main WEPPcloud host. A container using the host's bind-mounted
  NFS path does not provide that isolation.
- Reduce long client-side tree traversals: stage archive construction on local
  scratch and publish the completed artifact, exclude unnecessary fork output,
  or use a NAS-supported server-side snapshot/clone when semantics and access
  controls can be proven. Final publication to NFS can still block, but the
  vulnerable RPC window and metadata load are smaller.
- Evaluate NFS client/server redundancy or session trunking only with the NAS
  vendor and representative failure tests. Extra network paths help only when
  the server/export supports the corresponding failover semantics; they do not
  cure a pathological inode or saturated storage pool.
- Do not change the authoritative writable run mount from `hard` to `soft` as
  a blanket fix. Linux NFS documentation warns that `soft`/`softerr` timeout
  behavior can cause silent data corruption. Lower `timeo`/`retrans` values do
  not create a final timeout on a hard mount and can amplify retries or false
  outage messages under ordinary storage latency. A separate soft mount is
  defensible only for read-only or reconstructible data whose error handling,
  cache-sharing behavior, and mount isolation have been explicitly tested.
  The legacy `intr` option is ignored by modern kernels; use the exact-child
  `SIGKILL` path described above when the wait is killable.

References: Linux [`nfs(5)`](https://man7.org/linux/man-pages/man5/nfs.5.html)
documents hard/soft recovery behavior and the integrity warning; Linux
[`umount(8)`](https://man7.org/linux/man-pages/man8/umount.8.html) documents
forced/lazy unmount limitations; [`mountstats(8)`](https://man7.org/linux/man-pages/man8/mountstats.8.html)
documents per-mount NFS/RPC transport and delta statistics; Red Hat documents
the modern NFS
[`SIGKILL` recovery path](https://access.redhat.com/solutions/157873) and
[`client/network/server diagnostic workflow`](https://access.redhat.com/solutions/28211);
and the kernel
[`hung_task_timeout_secs`](https://docs.kernel.org/admin-guide/sysctl/kernel.html#hung-task-timeout-secs)
interface can provide host-level D-state detection. Kernel
[`TASK_KILLABLE` guidance](https://docs.kernel.org/next/driver-api/basics.html#c.wait_event_killable)
explains why a fatal signal can interrupt the observed wait. Detection is
diagnostic; it does not itself unblock the RPC.

### Concurrent Full-Output Fork and Loaded NAS Benchmark (2026-08-03)

At `2026-08-03T06:03:57Z`, default-queue fork job
`381be2e3-65a9-4882-87ca-46cbf4ecf86e` had been running for approximately
80 minutes. The job copied `compositional-disorganization` to `velvet-kiloton`
with `skip_wepp_runs_output=False`, so its `rsync` included the complete WEPP
output tree:

```text
rsync -a --stats . /wc1/runs/ve/velvet-kiloton/
```

The job ran on `wepp2`, even though it appeared in the default queue viewed
from `wepp1`; both hosts share the RQ backend and NAS. Its RQ heartbeat remained
current and the worker container was healthy. Process inspection on `wepp2`
showed two `rsync` processes blocked in the NFS RPC wait channel:

```text
PID     STAT  ELAPSED   WCHAN
715423  D     01:19:46  rpc_wait_bit_killable
715427  D     01:19:46  rpc_wait_bit_killable
```

Later samples showed the processes alternating between runnable and NFS-wait
states while NAS traffic continued. This was a slow, active copy rather than a
stale RQ job. It also confirms that a fresh heartbeat and `started` state do not
establish healthy I/O progress.

The canonical delete/recreate benchmark was run on `wepp1` while this
full-output fork and the normal production workload were active. Unique targets
were used and removed by the benchmark:

```text
python3 tools/benchmark_nfs_delete.py \
  /geodata/wc1/benchmarks/delete-test-20260803T0602Z \
  /tmp/delete-test-20260803T0602Z \
  --fsync-files --fsync-dirs --sync
```

Results:

```text
delete_benchmark_results
- root=/geodata/wc1/benchmarks/delete-test-20260803T0602Z files=3100 dirs=30 size_mb=12.11 create_s=57.451 delete_s=4.249 rewrite_s=56.910 sync_s=0.422
- root=/tmp/delete-test-20260803T0602Z files=3100 dirs=30 size_mb=12.11 create_s=0.724 delete_s=0.093 rewrite_s=5.573 sync_s=0.361
```

Comparison with the historical production result in this document:

| Phase | Historical production | Loaded 2026-08-03 | Ratio |
|---|---:|---:|---:|
| Create | 30.376 s | 57.451 s | 1.89x slower |
| Delete | 4.980 s | 4.249 s | 0.85x |
| Rewrite + file/directory fsync | 34.456 s | 56.910 s | 1.65x slower |
| System-wide sync | 1.235 s | 0.422 s | 0.34x |

Create, delete, and rewrite took `118.610 s` in the loaded run versus
`69.812 s` historically, or `1.70x` longer. The `/tmp` control remained near
its historical range, isolating the material slowdown to the NAS/NFS path
rather than general host CPU performance. Do not use the `sync_s` ratio as a
path-specific conclusion because `os.sync` flushes system-wide state.

The production mount still matched the recommended NFSv4.2 profile and client
RPC retransmissions were zero. No new server-not-responding, stale-handle, or
zero-byte-write kernel messages were found. However, `nfsiostat` showed strong
queuing. A post-benchmark interval included read operations with `35.626 ms`
average RTT, `464.720 ms` average execution time, and `429.004 ms` average queue
time.

Assessment: during this observation window, the NAS was approximately
`1.7x-1.9x` slower than the historical production baseline for the
small-file create/rewrite workload that resembles WEPP preparation. The
evidence supports active NAS saturation or contention, with the same-NAS
full-output fork as a material contributor. It does not by itself establish a
permanent hardware regression; repeat the benchmark after large copy and
delete workloads drain to distinguish persistent degradation from load-driven
contention.

Containment and rollout work is tracked in the
[Fork/Archive Serial Queue Isolation work package](../work-packages/20260803_fork_archive_serial_queue/package.md).
The proposal serializes top-level fork, archive-create, and restore jobs. Dev
forest and Forest test production retain one local consumer for behavioral
parity; the sole production consumer runs on otherwise-idle wepp3, which has
the production NFS mount via `docker/docker-compose.prod.wepp3.yml`. This
isolates worker signaling, remount, and host
fencing from wepp1 application services. The package also covers queued-wait
guidance, operator visibility, restore dispatch safety, and drain-first
rollback.

The serial worker reduces concurrent NAS pressure and limits a rare D-state
event to one otherwise-idle host; it does not make an uninterruptible NFS wait
cancellable or justify a second worker. Use Redis queue inspection plus
host-local process state, and fence wepp3 during recovery when the old process
cannot be proven dead.

## Production Incident: Stale NFS Handle During WEPP Watershed Close (2026-08-08)

Job `081511ff-e854-4d60-ad19-fdef4f89971a` for run
`mdobre-webbed-glue` failed on the production `wepp2` default worker while
closing a WEPP watershed output stream:

- RQ worker: `c7021dd8bf844dceb3e282b417875599`
- Worker container: `6c2f64355f8b...` on `wepp2`
  (`192.168.100.217`)
- Started: `2026-08-08T02:52:12.409143Z`
- Ended: `2026-08-08T03:08:56.959061Z`
- Elapsed: `1004.549918` seconds
- Run path: `/geodata/wc1/runs/md/mdobre-webbed-glue`
  (container view: `/wc1/runs/md/mdobre-webbed-glue`)
- Failure point: `wepp_runner/wepp_runner.py`,
  `_close_stream_with_diagnostics()`, at `stream.close()`
- Error: `OSError: [Errno 116] Stale file handle`

The worker's run path was backed by the production NFSv4.2 mount:

```text
nas.rocket.net:/wepp on /geodata type nfs4
rw,noatime,vers=4.2,hard,timeo=600,retrans=2,rsize=65536,wsize=65536,
acregmax=30,acdirmin=5,clientaddr=192.168.100.217,addr=192.168.100.101
```

Redis `exc_info`, `job.meta["exc_string"]`, and the run-scoped
`exceptions.log` contained the same stale-handle traceback. The run directory
was accessible from both `wepp1` and `wepp2` during follow-up, and narrowly
filtered kernel logs retained no matching NFS outage message for the failure
window. The evidence therefore attributes the job failure to an NFS stale-file
handle at the `wepp2` client/NAS filesystem boundary, but does not establish a
NAS-wide outage or distinguish among a transient remount, NFS state-recovery
event, export change, or server-side file replacement.

Operational takeaway: classify `Errno 116` during WEPP stream close as an
infrastructure/NFS failure rather than a model-computation failure unless
separate model evidence exists. Because close/flush did not complete reliably,
do not assume outputs are complete merely because files remain present. Verify
required artifacts before retrying or consuming results. A currently readable
run path shows recovery, not that the failed write was durable.

## Production Incident: Fork Preparation File Visibility Failures (2026-09-06)

Four undisturbify forks for a user's Norton Creek/Mill Creek watersheds were
investigated read-only on 2026-09-06 PDT (2026-09-07 UTC). Two Norton Ck Upper
forks failed before model execution; the Norton Ck and Mill Ck forks completed.
The failed runs were registered to the user's account, so missing outputs were
not caused by failed My Runs registration.

### Confirmed Evidence

Both fork jobs ran on wepp3 (`a178705c9981`, `docker-rq-worker-fork-archive-1`).
They copied and prepared the destination, then enqueued parallel WEPP input
preparation jobs. All three failed preparation jobs ran on wepp1
(`c7bd993b4fc0`, `docker-rq-worker-1`):

| Destination run | Failed job | Job ID | Failure time (UTC, 2026-09-06) |
| --- | --- | --- | --- |
| `anarchistic-pannier` | `_prep_soils_rq` | `d653a3f2-1217-4158-a27b-7230cc07bebe` | 15:19:59.347763 |
| `unopened-roasting` | `_prep_managements_rq` | `dd2cb70a-2c02-449e-bc7e-418944d9a75b` | 15:32:45.115311 |
| `unopened-roasting` | `_prep_climates_rq` | `ae6a8b41-d472-4c45-ad4b-bb4dabba0313` | 15:32:45.116413 |

Redis/RQ `job.exc_info` recorded the same failure path for all three:

```text
Wepp.getInstance(wd)
  -> NoDbBase._hydrate_instance(...)
  -> if not _exists(filepath): raise FileNotFoundError(...)

FileNotFoundError: '/wc1/runs/an/anarchistic-pannier/wepp.nodb' not found!
FileNotFoundError: '/wc1/runs/un/unopened-roasting/wepp.nodb' not found!
```

Concurrent preparation jobs on wepp2 (`ee6056bc19a5`) successfully loaded the
same destination controllers: management/climate preparation for
`anarchistic-pannier`, and slope/soil preparation for `unopened-roasting`.
Slope preparation for `anarchistic-pannier` also succeeded on wepp1. This was
not a persistent absence affecting every worker.

At inspection, both files existed on the host and were readable, valid JSON
inside wepp1's `rq-worker` container. Host file modification times were
15:19:59.017736 UTC and 15:32:44.900430 UTC, respectively, shortly before the
failed jobs. Host/container mapping:

```text
/geodata/wc1/runs/<prefix>/<runid>/wepp.nodb
/wc1/runs/<prefix>/<runid>/wepp.nodb
```

`findmnt -T` on wepp1 showed the production mount:

```text
/geodata nas.rocket.net:/wepp nfs4
rw,noatime,vers=4.2,rsize=65536,wsize=65536,acregmax=30,acdirmin=5,
hard,proto=tcp,timeo=600,retrans=2,local_lock=none,addr=192.168.100.102
```

### Interpretation and User Impact

The working hypothesis is a transient NFS file-visibility/cache failure under
the fork's burst of small-file activity. Worker placement does not establish
wepp3 as the cause. The exceptions prove
that the loader's existence check failed; they do **not** identify the exact
NFS/client/server mechanism or establish NAS hardware failure. No packet trace
or underlying `stat()` errno was captured. The deployed NoDb writer uses a
synced temporary file and `os.replace`; the investigation did not establish an
application unlink/recreate gap.

The parent fork jobs finished enqueueing work, but failed prerequisites left
WEPP completion and fork finalization deferred, with empty `wepp/output/`
directories. Thus parent-job completion was not workflow completion, and the
user saw progress without receiving outputs. Root fork jobs:

- `anarchistic-pannier`: `28ccb60f-2eaa-480c-aafd-08b325e24ef4`
- `unopened-roasting`: `57b95e9d-762b-4016-ba48-71317b6983bf`

The two other undisturbify forks, `missing-ecstasy` and `anaesthetic-oxide`, had
finished WEPP completion/finalizer jobs and populated output directories.

Evidence was collected with `Job.fetch`/`job.meta`/`job.exc_info`, worker Redis
metadata, `docker ps` host mapping, host `stat`/`findmnt`, and read-only file
opens through `wctl exec -T rq-worker python -`. No retries, mount changes,
service restarts, or production code changes were performed.

Follow-up: investigate file visibility at the cross-host handoff, capture the
underlying filesystem error if it recurs, and ensure prerequisite failures
reach fork workflow status rather than leaving finalization indefinitely
deferred. Recovery of the failed jobs remains outstanding.
### Implemented Hardening (FORK-READ-01)

The [work package](../work-packages/20260906_fork_read_retry_hardening/package.md)
implements local protection for transient initial WEPP preparation reads and
fork prerequisite failure reporting. Production rollout and a full
production-equivalent fork/undisturbify exercise remain pending.

Initial Wepp/Watershed controller loads in the six preparation entry points
share a 120-second retry budget for ENOENT and ESTALE. Delays start at 2
seconds and double to at most 10 seconds. Only filesystem stat/open/read
operations retry; parsing, writes, translation and model execution do not.
Optional absence returns None immediately. Other errno values fail immediately.
The underlying exception retains its errno and filename. These application
limits cannot interrupt a blocked hard-NFS syscall.

Operator logs use `NoDb initial read retry`, `recovered`, `exhausted`, or `failed`
with operation, errno, path, attempts, elapsed seconds, host, run and job. Use
recovery/exhaustion counts to evaluate the burst-of-small-files hypothesis;
worker placement alone is not causal evidence. Do not increase retry budgets
without reviewing recurrence evidence and added worker occupancy.

A failed fork WEPP child atomically updates the matching destination receipt
with `state=failed` and `failed_job_id`, then publishes source fork diagnostics.
The worker supervisor also reports abrupt work-horse death where RQ cannot run
the child failure callback. Stale receipts, foreign lineage, duplicate reports
and succeeded outcomes cannot publish a new failure. Active siblings are not
canceled; aggregate polling becomes failed after those siblings quiesce, even
when strict descendants remain deferred. Failure does not imply model outputs
are complete or safe to consume.

This protects consumer reads during fork activity; it is not a wepp3-specific
mitigation or proof of the NAS failure mechanism. Existing incident jobs are
not automatically retried by this change. Deploy worker support before enabling
new callback-bearing fork submissions; the live workflow must pass under
production-equivalent identities, mounts and orchestration before rollout.

## Production Incident: TOPAZ Raster Temporarily Invisible to Watershed Summary (2026-09-23)

Assessment: **likely transient NFS visibility at a wepp2-to-wepp1 handoff**,
with the exact client/cache/server mechanism unconfirmed. This is not evidence
of persistent raster loss or a confirmed NAS outage. Investigation was read-only
on 2026-09-23 at approximately 19:20–19:23 UTC.

The affected run was `mdobre-marriageable-aspect`. Its host raster path is
`/geodata/wc1/runs/md/mdobre-marriageable-aspect/dem/topaz/SUBWTA.ARC`;
the web container consumes `/wc1/runs/md/mdobre-marriageable-aspect/dem/topaz/SUBWTA.ARC`.
The failure was an HTTP watershed-summary render, not a failed RQ job:
`query_watershed_summary` → `reports/subcatchments.htm` →
`watershed.edge_hillslopes` → `identify_edge_hillslopes` → `rasterio.open`.
The template's lazy edge calculation exposed the unavailable raster.

### Confirmed Timeline and Artifact Evidence

All times below are UTC on 2026-09-23.

| Time | Evidence |
| --- | --- |
| 00:53:52.866868 | Redis/RQ records start of `build_subcatchments_rq`, job `8e86a429-4f46-444a-8ae3-5f139f925a3c`. Timestamped wepp2 `rq-worker` logs establish producer placement. |
| 00:54:02.514780 | Raster modification and change times observed during inspection; size 999,404 bytes, inode 167881000. These are retrospective metadata, not a capture of visibility at failure. |
| 00:54:04–00:54:09 | wepp2 logs show Peridot abstraction followed by `_peridot_post_abstract_watershed`. |
| 00:54:10.769159 | Producer job finished with no `exc_info`; worker `e8b1878dc138401b8596c02b1d58ad88`. |
| 00:54:10.976923 | wepp1 web log records `RasterioIOError: .../SUBWTA.ARC: No such file or directory`, about 0.208 seconds after producer completion. Run `exception_factory.log` records the same traceback at 00:54:10.978440, error ID `d92653b35f064f34b7a0ec57c3c5092a`. |
| 00:54:11.782309 | Follow-on `abstract_watershed_rq` job `b0a49fc3-f94a-48a1-8d59-5052494d58d7` finished on wepp1 without `exc_info`; this alone does not prove raster readability. |
| 19:21:17 onward | Full Rasterio band read succeeded inside wepp1 `weppcloud` as UID 1002/GID 130, matching Gunicorn identity. A separate call to the exact `identify_edge_hillslopes` helper also succeeded and returned an empty set. |

The current raster parses as AAIGrid, 453 columns × 441 rows, one band,
EPSG:32611, values 0–3104 with 984 distinct values. Its SHA-256 is
`fce2d0a1dcdf9658c0bb84a3d74adec774419c8ea2b365393eb0027b62144f88`.
Host and container `stat` succeeded. The run log contains no later
subcatchment rebuild, and the observed mtime/ctime precede the failure by
approximately 8.46 seconds. These facts favor temporary visibility over a
raster that was only generated after the failed request.

At inspection, `weppcloud` was running and healthy; `rq-worker`,
`rq-worker-batch`, and `rq-engine` were running. `findmnt -T` confirmed
`nas.rocket.net:/wepp` on `/geodata`, NFSv4.2, `hard`, `acregmax=30`,
`acdirmin=5`, `timeo=600`, `retrans=2`, and 65,536-byte read/write sizes.
The wepp1 kernel journal had no entries in the 00:45–01:05 UTC incident
window; the broader same-day NFS/RPC search also returned no matches.
This provides no positive evidence of a transport outage, but does not exclude
a transient lookup/visibility problem.

### Interpretation, Limits, and Follow-up

The producer/consumer host split, immediate handoff, pre-error file timestamps,
and successful later read through the actual consumer support an NFS visibility
race as the leading explanation. A stale directory or negative lookup cache is
a hypothesis, not a demonstrated root cause. No simultaneous cross-client
lookup, syscall trace, packet capture, or NAS-side evidence was retained at
failure; an application publication race cannot be conclusively excluded.
Later readability alone must not be recorded as proof of an NFS defect.

Evidence was collected using `wctl docker compose ps`, timestamped Compose logs
on both hosts, `Job.fetch` against Redis/RQ, run-scoped logs, `findmnt`, `stat`,
`journalctl -k`, and Python/Rasterio via `wctl docker compose exec -T weppcloud`.
The wepp1 checkout reported revision `5f94a99b935a3f5027b43d8330246f2ea3b3e255`.
No files were regenerated, jobs requeued, services restarted, or mounts changed.
The raster consumer is currently readable; a browser summary render was not
replayed, so this assessment does not claim full UI recovery or a deployed fix.

The smallest next action is to retry the summary request. If it recurs,
capture concurrent producer-host and web-container `stat`/open results, exact
UTC timestamps and syscall errors before rebuilding anything. Investigate the
cross-host publication/visibility boundary with that evidence; this incident
alone does not justify remounting NFS or adding blanket Rasterio retries.

## Small-File Read/Write/Delete + Metadata Microbench (2026-02-10)

This is a lightweight microbench intended to approximate UI pain on metadata-heavy paths (many small files).

Scope:
- Files: `2000`
- File size: `4096` bytes (payload `8192000` bytes, `7.8125 MiB`)
- Directory: single directory under `/wc1/benchmarks/meta-rwdel/`
- Work units:
  - `write`: create + write all files
  - `stat`: `stat()` all files (via `Path.iterdir()` loop)
  - `listdir`: enumerate directory entries once
  - `read`: read all files (shuffled order)
  - `delete`: `shutil.rmtree()` cleanup

Important caveats:
- This does not drop page cache and is not a disk bandwidth test; it is oriented toward small-file create/open/stat/unlink pressure.
- Read timings may be influenced by cache effects from the preceding write phase.

### wepp1 (production NAS, container `/wc1`)

Mount inside `weppcloud` container:

```
/wc1 nas.rocket.net:/wepp/wc1 nfs4 ... rsize=65536,wsize=65536,...,hard,...,acdirmin=5,...,addr=192.168.100.102
```

Timings:

```
files=2000 size=4096
write_s=14.742265
stat_s=0.099181
listdir_s=0.011301
read_s=5.689536
delete_s=2.322614
```

Derived rates:
- write: `135.7` files/s
- stat: `20165.1` files/s
- read: `1.373` MiB/s
- delete: `861.1` files/s

### forest.local dev NFS (container `/wc1`)

Mount inside `weppcloud` container:

```
/wc1 10.0.0.2:/ nfs4 ... rsize=32768,wsize=32768,...,soft,...,addr=10.0.0.2
```

Timings:

```
files=2000 size=4096
write_s=1.815811
stat_s=0.036887
listdir_s=0.008193
read_s=0.876737
delete_s=0.985464
```

Derived rates:
- write: `1101.4` files/s
- stat: `54219.5` files/s
- read: `8.911` MiB/s
- delete: `2029.5` files/s

### Ratios (wepp1 ÷ forest.local)

- write time: `14.742 / 1.816` = `8.1x` slower
- stat time: `0.0992 / 0.0369` = `2.7x` slower
- read time: `5.690 / 0.877` = `6.5x` slower
- delete time: `2.323 / 0.985` = `2.4x` slower

### Replication

Run inside the appropriate `weppcloud` container:

```bash
python - <<'PY'
import random
import shutil
import time
from pathlib import Path

root = Path('/wc1/benchmarks/meta-rwdel') / f"smallfiles_{int(time.time())}"
files = 2000
size = 4096

def write_files(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=False)
    data = b'x' * size
    for i in range(files):
        with open(p / f"f{i:05d}.bin", 'wb', buffering=0) as fp:
            fp.write(data)

def stat_all(p: Path) -> int:
    total = 0
    for f in p.iterdir():
        total += f.stat().st_size
    return total

def read_all(p: Path) -> int:
    paths = list(p.iterdir())
    random.shuffle(paths)
    total = 0
    for f in paths:
        with open(f, 'rb', buffering=0) as fp:
            total += len(fp.read())
    return total

def delete_all(p: Path) -> None:
    shutil.rmtree(p)

def timed(label, fn):
    t0 = time.perf_counter()
    res = fn()
    dt = time.perf_counter() - t0
    print(f"{label}_s={dt:.6f}")
    return res, dt

print('bench_root', str(root))
print('params', {'files': files, 'size': size})
_, t_write = timed('write', lambda: write_files(root))
(total_stat, t_stat) = timed('stat', lambda: stat_all(root))
(total_ls, t_ls) = timed('listdir', lambda: len(list(root.iterdir())))
(total_read, t_read) = timed('read', lambda: read_all(root))
_, t_del = timed('delete', lambda: delete_all(root))
print('totals', {'stat_bytes': total_stat, 'read_bytes': total_read, 'listdir_n': total_ls})
print('rates', {
    'write_files_per_s': files / t_write,
    'stat_files_per_s': files / t_stat,
    'read_mib_per_s': (total_read / (1024*1024)) / t_read,
    'delete_files_per_s': files / t_del,
})
PY

findmnt -T /wc1 -o TARGET,SOURCE,FSTYPE,OPTIONS
```

## nfsiostat Per-Op Latency + Concurrent stat() (2026-02-10)

This run captures per-operation RTT/EXE from `nfsiostat` during the same "many small files" workload, and pairs it with a multi-threaded `stat()` throughput run.

Tooling:
- Microbench helper: `tools/benchmarks/bench_nfs_smallfiles.py`
- Parameters: `--files 2000 --file-size 4096`
- Notes:
  - `nfsiostat` prints the first report as "since mount"; the capture pattern below sleeps before/after the phase so we can pull an interval report that corresponds to the benchmark activity.
  - `avg RTT` and `avg exe` are from `nfsiostat`'s "peak ops/s interval" for the given op.

### Setup Commands

Forest (dev NFS, mountpoint `/wc1`):

```bash
ROOT=/wc1/benchmarks/nfsiostat-oplat/forest_$(date +%s)
python3 tools/benchmarks/bench_nfs_smallfiles.py write --root "$ROOT" --files 2000 --file-size 4096

# READDIR/LOOKUP latency while repeatedly listing the same directory.
nfsiostat 1 999 -d /wc1 > /tmp/nfsiostat_forest_dir.txt & pid=$!
sleep 2
python3 tools/benchmarks/bench_nfs_smallfiles.py listdir --root "$ROOT" --files 2000 --file-size 4096 --repeat 1000
sleep 2
kill $pid; wait $pid || true

# GETATTR latency while forcing repeated stat()s by pathname.
nfsiostat 1 999 -a /wc1 > /tmp/nfsiostat_forest_attr.txt & pid=$!
sleep 2
python3 tools/benchmarks/bench_nfs_smallfiles.py stat-seq --root "$ROOT" --files 2000 --file-size 4096 --repeat 50
sleep 2
kill $pid; wait $pid || true

python3 tools/benchmarks/bench_nfs_smallfiles.py concurrent-stat --root "$ROOT" --files 2000 --file-size 4096 --threads 128 --repeats 10
python3 tools/benchmarks/bench_nfs_smallfiles.py delete --root "$ROOT" --files 2000 --file-size 4096
```

WEPP1 (production NAS, mountpoint `/geodata`):

```bash
ROOT=/geodata/wc1/benchmarks/nfsiostat-oplat/wepp1_$(date +%s)
python3 tools/benchmarks/bench_nfs_smallfiles.py write --root "$ROOT" --files 2000 --file-size 4096

nfsiostat 1 999 -d /geodata > /tmp/nfsiostat_wepp1_dir.txt & pid=$!
sleep 2
python3 tools/benchmarks/bench_nfs_smallfiles.py listdir --root "$ROOT" --files 2000 --file-size 4096 --repeat 1000
sleep 2
kill $pid; wait $pid || true

nfsiostat 1 999 -a /geodata > /tmp/nfsiostat_wepp1_attr.txt & pid=$!
sleep 2
python3 tools/benchmarks/bench_nfs_smallfiles.py stat-seq --root "$ROOT" --files 2000 --file-size 4096 --repeat 50
sleep 2
kill $pid; wait $pid || true

python3 tools/benchmarks/bench_nfs_smallfiles.py concurrent-stat --root "$ROOT" --files 2000 --file-size 4096 --threads 128 --repeats 10
python3 tools/benchmarks/bench_nfs_smallfiles.py delete --root "$ROOT" --files 2000 --file-size 4096
```

### Results

Mount snapshots:

```text
forest.local: /wc1   10.0.0.2:/              nfs4 ... soft ... rsize=32768,wsize=32768 ...
wepp1:        /geodata nas.rocket.net:/wepp   nfs4 ... hard ... rsize=65536,wsize=65536 ... acregmax=30,acdirmin=5 ...
```

Timing summary:

```text
forest.local:
- write (2000 x 4 KiB):  1.891 s
- listdir repeat=1000:   0.897 s
- stat-seq repeat=50:    2.769 s  (36.1k stats/s)
- concurrent stat 128t:  median 17.7k stats/s  (10 repeats)
- delete:                0.858 s

wepp1:
- write (2000 x 4 KiB):  14.865 s
- listdir repeat=1000:   1.125 s
- stat-seq repeat=50:    2.607 s  (38.4k stats/s)
- concurrent stat 128t:  median 12.9k stats/s  (10 repeats)
- delete:                2.498 s
```

`nfsiostat` peak-interval per-op latency (RTT/EXE):

```text
forest.local:
- READDIR: ops/s=7      avg_RTT_ms=1.714  avg_exe_ms=1.857
- GETATTR: ops/s=2000   avg_RTT_ms=0.160  avg_exe_ms=0.174

wepp1:
- READDIR: ops/s=15     avg_RTT_ms=2.333  avg_exe_ms=2.333
- GETATTR: ops/s=1289   avg_RTT_ms=0.320  avg_exe_ms=0.346
```

### Takeaways

- For this workload, WEPP1's metadata ops (READDIR/GETATTR) are only modestly slower than forest.local, but small-file create/write and delete are much slower.
- If a "loading a run" path performs many tiny writes (cache artifacts, log fan-out, JSON rewrites) in addition to metadata traversal, the write amplification on the NAS-backed NFS mount can dominate the wall time even when `stat()`/`readdir()` look reasonable.

## Run-Tree Inode + `stat()` Pressure (Why NoDir)

In addition to latency, the production NAS-backed NFS mount is consuming inodes at scale:

```text
Filesystem              Inodes     IUsed     IFree IUse% Mounted on
nas.rocket.net:/wepp 249999994 149273382 100726612   60% /geodata
```

WEPPcloud project runs create `landuse/`, `soils/`, `climate/`, and `watershed/` trees that can include per-hillslope files (often multiple files per hillslope). As the rest of the stack gets faster and supports larger watersheds, it is normal to see 10k+ hillslopes, which turns these directories into tens of thousands of small files.

The browse service needs per-entry metadata (name/mtime/size and directory child counts) to render the run file tree, which amplifies NFS metadata RTT (`stat()`/`readdir()` costs) even when total bytes are small.

Direction:
- Archive `landuse/`, `soils/`, `climate/`, and `watershed/` as `.nodir` artifacts (zip container, differentiated from generic/user `.zip` files).
- Keep `wepp/` as a real directory (WEPP executables require filesystem paths).
- Treat archive-backed trees as “directory-like” in browse and internal code.

See:
- Work package: [`docs/work-packages/20260214_nodir_archives/package.md`](../work-packages/20260214_nodir_archives/package.md)
- Contract: [`docs/schemas/nodir-contract-spec.md`](../schemas/nodir-contract-spec.md)

### Post-Hardening Recurrence (2026-09-07 UTC)

Fork root `5c241491-0fa0-4cba-b737-b72c57fc87a4` copied `inconclusive-nod`
to `fiduciary-sending` and queued WEPP preparation at approximately 05:56:58 UTC.
All four initial preparation jobs ran in wepp1 worker container `e43a96e9220b`
and failed around 05:57:03 UTC. Slope job
`4297b546-cec0-4263-b4d4-b2cc5dc77051` is the user-visible failing prerequisite;
management, soils and climate failed on the same path as well.

Worker logs confirm eight `stat` attempts per job against
`/wc1/runs/fi/fiduciary-sending/wepp.nodb`, each returning ENOENT. Exhaustion
was logged at 4.504–4.505 seconds: the five-second budget could not accommodate
the next one-second delay. This confirms the retry path executed and the chosen
budget did not cover this occurrence. The new failure callback correctly
reported the failed prerequisite in the fork console.

Read-only follow-up found the 2,287-byte file on all three hosts and readable
inside both wepp1/wepp2 worker containers as UID 1002/GID 130. Its reported mtime
was 05:56:58.352910 UTC. This establishes later visibility, not when the failed
client first regained visibility. Current mount observations: wepp1 NFSv4.2
uses server address 192.168.100.102; wepp2 NFSv4.2 and wepp3 NFSv3 use
192.168.100.101. These differences are context, not evidence of host causality.

The small-file-burst/visibility hypothesis remains open. The producer's readiness
check did not ensure consumer visibility. Further hardening needs measured
consumer-side visibility timing; this incident does not establish a sufficient
replacement retry budget. No mount changes or job recovery were performed.


### Retry Budget Correction (2026-09-07 UTC)

The operator directed immediate correction of the too-short retry policy using
this document's existing measurements: create 30.376 seconds, rewrite 34.456
seconds and system-wide sync 1.235 seconds. ADR-0049 now specifies a 120-second
shared budget with delays of 2, 4, 8, then 10 seconds. This supersedes the original
five-second policy and the recurrence note's suggestion to wait for more timing
evidence before correcting it. The precise NAS visibility bound remains unknown.
Healthy reads have no delay; optional absence and non-transient errors remain
immediate. Only initial filesystem reads retry, never mutations or whole jobs.
