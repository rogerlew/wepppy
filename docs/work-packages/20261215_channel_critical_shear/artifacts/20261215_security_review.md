# Security review

Independent reviewer contract_boundary and implementing agent Codex, 2026-12-15 UTC. High triage because this adds a public utility and downloads. Scope covers the approved [contract](../../../ui-docs/contracts/interfaces-utilities.md#variable-channel-critical-shear-calculator) after checkpoint 30744b3cb and implementation 72a610c62.

## Surface checks and findings

The existing Utilities GET allowlist selects a fixed template. No arbitrary paths, new server submission, authentication changes, CSRF exemptions or run access. Existing unknown slug and role tests remain in place. The project anchor uses the existing optional guard, a prefixed URL, and noopener and noreferrer. A browser opened the actual rendered anchor with no referrer or opener.

The untrusted surface is user-entered numeric data. The browser reads finite numbers, validates order and sign, and uses textContent. CSV contains a fixed header and generated numeric rows with a fixed download name. Raw input text never becomes markup, spreadsheet expressions or URL parameters. Invalid edits remove old output. The Blob URL is revoked. Offline Playwright recorded zero edit and export requests and read back the modified CSV. See [correctness review](20261215_correctness_review.md) for valid and error states.

The static XLSX and source both hash to SHA-256 `b933d0c4c2c817e2800b10226b45b88630e7b59e3a08877fa8d230b1c2024416`. The portal download had the same bytes. ZIP integrity passed. The reviewer found no external relationships, macros or embedded objects. No project file, server temporary file, upload, credential, worker, service, dependency or network calculation was added. Like the QR utility the browser owns the downloaded file. Project archive controls are unaffected.

## Verdict

Passed. Zero unresolved high, medium or low findings. Scope is local feature assurance. No deployment or live identity verification claimed. Restore the prior anchor and remove this registration to roll back without migrating data.
