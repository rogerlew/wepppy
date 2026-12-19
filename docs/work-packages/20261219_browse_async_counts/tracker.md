# Browse counts tracker

- 2026-12-19 UTC: scoped the stall and proposed a contract checkpoint.
- [Plan](prompts/active/implementation.md)
- [Decision](artifacts/20261219_contract_decision.md)
- 18:37 UTC: independent correctness and security reviewers accepted the
  draft single-JSON design for review. Require no false zeros, independent
  child authorization, restricted log, private, wildcard and symlink cases.
- 18:42 UTC: operator requested comparison of progressive delivery and
  dynamic chunking including batch runs. The original JSON draft remains
  uncommitted. A stream would require an updated contract and review.
  No application code or production changes.

## Transport comparison

WEPP1 read-only inspection found 15 root folders including restricted
_logs and eight batch runs directories with 0, 4, 32, 32, 93, 93, 93 and
170 child directories. Browse limits each page to 100 entries. Per-request
batch observation may check Redis for an active attempt.

Local Chromium via Caddy 2.11.2 with the Browse proxy transport and
Starlette. Synthetic count jobs took 30 ms except the third at 2 s, with
three concurrent slots. Dynamic groups used ceil(N/8) names per request.
No production auth, batch observation or NFS cost was simulated. Each cell
shows requests / first count in ms / counts received within 500 ms.

| Transport | 14 folders | 100 folders |
| --- | --- | --- |
| Single JSON | 1 / 2010 / 0 | 1 / 2012 / 0 |
| Dynamic groups | 7 / 40 / 12 | 8 / 406 / 13 |
| Per folder | 14 / 43 / 13 | 100 / 41 / 23 |
| Streamed NDJSON | 1 / 37 / 13 | 1 / 39 / 30 |

The stream delivered results independently through the local proxy. Initial
HTML still requires its own parent listing. Bound count work across requests
within each worker and stop scheduling when clients leave.
