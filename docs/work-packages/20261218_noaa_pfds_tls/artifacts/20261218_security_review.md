# Security review of temporary PFDS trust change

Codex operator review, 2026-12-18 UTC, `ops/noaa-pfds-tls`. High impact triage because each worker's certifi file applies across outbound destinations. [Scope and hashes](../tracker.md#production-receipts) and [valid states](20261218_correctness_review.md#states-and-errors) bound this assessment.

## Controls and findings

- Issuer substitution would affect all users of the bundle. The HTTPS download matched the [DigiCert SHA-256 listing](https://knowledge.digicert.com/general-information/digicert-trusted-root-authority-certificates). OpenSSL validated the intermediate against the unchanged original roots with other CA sources disabled. All production probes used verification. The earlier Forest diagnostic included a public unverified response inspection, which supplied no trust material.
- Requests 2.33.0 and urllib3 2.8.0 used OpenSSL 3.5.10 with TRUSTED_FIRST and no partial-chain flag. No CA overrides were set. A valid NOAA hostname passed and wrong.invalid failed against the same leaf and bundle on all four. Reassess other runtime versions and distrust or issuer changes before reuse.
- Root used isolated Python for file writes only. Verified image, container hostname, local regular file, parent ownership, modes and hashes protect against wrong targets and path substitution. A timestamped exclusive backup and same-filesystem rename prevent partial publication. [Negative checks](20261218_qa_review.md) exercised rejection and reversal.
- No host mount, secret, network destination in application code, authentication, queue or authorization change. The extra issuer may influence other TLS clients using this file. Retire it using the [original-bundle test](../../../infrastructure/noaa-pfds-worker-tls.md#rollback-and-retirement).

## Verdict

No unresolved high or medium security finding identified in this bounded operator review. The evidence supports the temporary mitigation only. Independent package sign-off and retirement remain open.
