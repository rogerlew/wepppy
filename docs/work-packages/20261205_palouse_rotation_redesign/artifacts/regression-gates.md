# Repository regression gates

## Coverage and reproduction

The first sweep used a frozen candidate based on `04c3a83c0`, with a SHA-256 digest of `bbc89a2accaab6131e78b2ea3c89befd47e11fe6228e5c12bd82e7b8ffdb6d16` for its changed-file inventory. WCTL collected 15,793 selected tests in 879 modules and deselected the 99 opt-in Disturbed matrix tests. The SHA-256 digest of the ordered selected node IDs is `8e13490ca07a6f0f99fff7504d71830a532bf9cc9bd9a0dc5ed14bc1ce092010`. Four disjoint module groups covered every selected ID once. WCTL recorded an empty source-change and runtime-change list in each completed receipt.

On this host, the validation directory is `/workdir/palouse-suite-TGld5y`. Each worker uses its own checkout, Redis instance, PostgreSQL database, scratch directory and Docker network. The databases start from a schema-only dump. WCTL borrows the matching browser installation and verifies both parser executables and the paired native package before running pytest. The post-audit wrapper also assigns a shard-private filesystem lifecycle-lock root. To repeat collection and execution on a committed revision after the Forest audit, use `/workdir/palouse-suite-TGld5y/post-audit <commit>`. The wrapper runs `wctl run-pytest -- tests --collect-only -q`, partitions by module and then runs `wctl run-pytest -- <module paths> -q --tb=short` in each checkout. Each receipt contains the complete module list and preflight inventory. The canonical single-worker equivalent in a provisioned runtime is `wctl run-pytest -- tests -q --tb=short`.

| Initial sweep | Passed | Skipped | Failed | WCTL receipt ID |
| --- | ---: | ---: | ---: | --- |
| Shard 0 | 3,900 | 190 | 0 | `f02426a945494bbdb75fc832f4fffeda` |
| Shard 1 | 3,800 | 146 | 9 | `7a30d7820bb54c8d93cf72e2fe0323ab` |
| Shard 2 | 3,925 | 89 | 3 | `fd5f25a14f7a4232b9740a905158028d` |
| Shard 3 | 3,609 | 120 | 2 | `ca5191cfb248447b8784ac0ef85db898` |

**Initial total** 15,234 passed, 545 skipped and 14 failed.

## Failure dispositions

- The Roads publication guard found a package-owned change to the native symbol inventory. The reviewed source delta records the new conductivity symbol and preserves the historical routing evidence and report hashes. The full publication module passed all three tests at `29c5ff8ba` (receipt `a451a1008d334491885e874de5d2d631`).
- Seven GL dashboard tests use a Ron fixture missing `reference_overlays`. Two sensitive archive recovery cases observe the query publication read-lock file on rejection. All nine failed identically on the clean pre-feature baseline `96305c846` (receipt `1d0588ebd57e43c4902f1e69d077899a`).
- The missing-workspace batch deletion test expected one catalog lock and found two. The pre-feature baseline produced the same assertion and passed the Roads guard (receipt `1081c1738e0346cdb48befabbe4a8528`).
- Three session-token tests on shard 2 encountered operating-system lock contention between concurrent suites for synthetic run `run-1`. The traceback shows `fcntl.flock` raised `BlockingIOError` in admission middleware. The full session route module passed all 59 tests in isolation on the pre-fix candidate (receipt `04fa022f2d954340ae57412223339d10`) and on the corrected candidate with a shard-private lock directory (receipt `46399b40c1f247469294e1e8edd7e5db`).

## Focused release checks

The first corrected production and Landuse control selection passed 475 tests (receipt `04240cbf4f1542d89b7c984ea16b5460`). With revision 3 of both vendored WEPP executables at `4d5eadc7f` and the paired extension at `4ca542e34`, 517 tests passed (receipt `a4267649cacb408eadb215febfbeb3ae`). This included all runner tests, both Landuse/Pure UI route modules, binary policy, generated management map, native startup, Palouse matrix harness and WEPP-WQ interchange/report tests. Both executable hashes matched their committed sidecars.
