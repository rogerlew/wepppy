# Full feature access validation

## Account and service acceptance

The isolated broad gate at `42c3bbb0c` passed all 723 selected tests across 22 feature-access, registry, Admin, account identity, token, cross-service, RQ engine and query-engine modules. Each test ran within the full repository selection. A separate focused run passed 592 tests, including the grant, a newly registered group and revocation with an existing signed token. [Security review](20261206_security_review.md)

A Chromium session exercised the production Flask forms and shared access evaluator against a private PostgreSQL schema and Redis. A synthetic collaborator enabled PowerUser and minted a token. The token could not access protected Batch. Admin then granted `full-feature-access` through the membership form. Ag Fields required the collaborator to accept the internal access statement. After acknowledgment, the session could act on Ag Fields and the previously issued token could inspect Batch. Revoking the grant denied both without a new login or token. The Admin audit table retained the grant and removal reasons. [Sanitized browser receipt](browser-full-grant-receipt.json)

The existing feature-group browser smoke stopped on seven profile links with contrast ratio 4.35 against the expected 4.5. With production static assets built, the same color-contrast rule and selectors failed on the clean pre-feature parent `bb8d33dff`. The separate functional run exercised universal membership and previously issued tokens through all four access transitions.

## Broad suite

WCTL collected 15,786 selected tests at `42c3bbb0c` and deselected 99 opt-in Disturbed matrix cases (receipt `a26e4a4bc3de421bb7f8ff9ded73917c`). Two disjoint module groups cover every selected node ID. Each runs on a frozen checkout, its own network, Redis, PostgreSQL database, scratch and filesystem lock directory. Browser dependencies were installed from the branch lock with the production `npm ci --legacy-peer-deps` command. The native release is `44dbe7e72`, shared object SHA-256 `94da623c1a9747a73606f1cccd05de2ab5cc41dffca50327ecd63bbe86833164`.

The per-worker WCTL receipts and pytest reports are in `/workdir/feature-access-suite-I5RSMD/shard-{0,1}/.wctl-test-runs`. The host reproduction command is `/workdir/feature-access-suite-I5RSMD/launch-final 42c3bbb0c`. The provisioned single-worker equivalent is `wctl run-pytest -- tests -q --tb=short`. The same host’s `browser-run` runs the repository smoke using the isolated server from `tests/weppcloud/feature_access_browser_server.py`. Set `PRIVATE_BROWSER_SPEC=local-full-grant.spec.js` to reproduce the universal-grant scenario.

### Final result

The local run completed every selected test once across the retained results. **15,224 passed, 545 skipped and 17 failed.** The 22 feature and identity modules contributed 723 passes. The ordered node-ID inventory has SHA-256 `741a9107adaea2374a0c1dbcf46366482cfa6ee9f029af9608608eef6d358b2d`.

At 04:38 UTC a host-wide Compose stop terminated the first workers after 8,382 completed tests. The continuation covered precisely the remaining 7,404 node IDs in a separate Compose project, with the host Docker socket blocked and independent worker networks. The continuation receipts are `b909303881b84710a402175ae82267cb` and `657111d892de43c98b02b90d3b6e3465`. Both report empty source and runtime change inventories.

| Failures | Finding and replay |
| ---: | --- |
| 7 | GL dashboard tests use a Ron fixture without `reference_overlays`. |
| 2 | Rejected archive restores leave the query publication lock file. |
| 1 | Missing-workspace batch deletion creates two catalog locks. The three preceding groups reproduced on the clean parent at `bb8d33dff` (receipt `45d80b32519347fe9a2fe220ebdac93c`). |
| 4 | The interfaces fixture does not provide the `public_utilities` template global. All four failed on the clean parent and six other cases in that module passed (receipt `0e4a637b0dd542588702675a63b72115`). |
| 1 | Zero-reference climate input produced a row with 12 fields where 13 are required. The clean parent reproduced the same assertion and exception (receipt `64ce4c680fb445eda631510f351fabb5`). |
| 1 | The scratch mount masked the image's DuckDB spatial extension. The baseline failed in that environment (`0ce2ad97b24e447ea03f0d9fbe04cb83`). Restoring the packaged extension made the candidate GeoJSON query pass (`e4f2c723b65d4bedbf76eb30e51686a7`). |
| 1 | The Omni malformed-request matrix used a cached synthetic `run-123` directory left by a previous test. The agriculture report checks the canonical parent path before looking up feature entitlements. With the stale cache the pre-feature parent failed (receipt `003dcf464fff4bdcad304f2cc6f61297`). With the canonical cache the candidate passed (`02564bf97339431087ad85a390fb35ff`). |

### Remote advisory CI

Runner-02 initially had less than the upload retention guard's 10 GiB reserve. A 6-GiB private scratch mount reproduced the exact accepted-copy failure on the clean pre-feature parent (`d405c457709b437b8316cc8d4303df59`), and the same test passed there with adequate storage (`f61cb3dd051f44b3b8e5450f8432dc85`). After GitHub and the host confirmed the runner was idle, operator-authorized Docker builder cache cleanup increased available space from 7,367,622,656 to 20,126,167,040 bytes. The before/after inventories of image IDs, container IDs and volume names matched.

The repeat on PR head `3347f3cf5` passed the original disk-reserve case and reached 5,711 passes and 346 skips before stopping at the baseline climate parser failure. The advisory job remains red. Both required checks, `integration-governance` and `integration-governance-policy`, passed on that head. The changes after the locally tested implementation `42c3bbb0c` through that PR head are documentation. [Initial CI job](https://github.com/rogerlew/wepppy/actions/runs/47608111230/job/145953284237) · [Retry after cleanup](https://github.com/rogerlew/wepppy/actions/runs/47608111230/job/145957030905)

The feature-access implementation passed its release tests. Independent baseline comparisons and runtime replays account for all 17 broad-suite failures. The browser receipt covers the grant's effect on a separately issued token and its immediate revocation.
