# Full feature access validation

## Account and service acceptance

The isolated broad gate at `42c3bbb0c` passed all 723 selected tests across 22 feature-access, registry, Admin, account identity, token, cross-service, RQ engine and query-engine modules. Each test ran within the full repository selection. A separate focused run passed 592 tests, including the grant, a newly registered group and revocation with an existing signed token. [Security review](20261206_security_review.md)

A Chromium session exercised the production Flask forms and shared access evaluator against a private PostgreSQL schema and Redis. A synthetic collaborator enabled PowerUser and minted a token. The token could not access protected Batch. Admin then granted `full-feature-access` through the membership form. Ag Fields required the collaborator to accept the internal access statement. After acknowledgment, the session could act on Ag Fields and the previously issued token could inspect Batch. Revoking the grant denied both without a new login or token. The Admin audit table retained the grant and removal reasons. [Sanitized browser receipt](browser-full-grant-receipt.json)

The existing feature-group browser smoke stopped on seven profile links with contrast ratio 4.35 against the expected 4.5. With production static assets built, the same color-contrast rule and selectors failed on the clean pre-feature parent `bb8d33dff`. The separate functional run exercised universal membership and previously issued tokens through all four access transitions.

## Broad suite

WCTL collected 15,786 selected tests at `42c3bbb0c` and deselected 99 opt-in Disturbed matrix cases (receipt `a26e4a4bc3de421bb7f8ff9ded73917c`). Two disjoint module groups cover every selected node ID. Each runs on a frozen checkout, its own network, Redis, PostgreSQL database, scratch and filesystem lock directory. Browser dependencies were installed from the branch lock with the production `npm ci --legacy-peer-deps` command. The native release is `44dbe7e72`, shared object SHA-256 `94da623c1a9747a73606f1cccd05de2ab5cc41dffca50327ecd63bbe86833164`.

The per-worker WCTL receipts and sanitized pytest reports are in `/workdir/feature-access-suite-I5RSMD/shard-{0,1}/.wctl-test-runs`. The host reproduction command is `/workdir/feature-access-suite-I5RSMD/launch-final 42c3bbb0c`. The provisioned single-worker equivalent is `wctl run-pytest -- tests -q --tb=short`. The same host’s `browser-run` runs the repository smoke using the isolated server from `tests/weppcloud/feature_access_browser_server.py`. Set `PRIVATE_BROWSER_SPEC=local-full-grant.spec.js` to reproduce the universal-grant scenario.
