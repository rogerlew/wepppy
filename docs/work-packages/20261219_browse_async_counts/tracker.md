# Browse counts tracker

- 2026-12-19 UTC: scoped the stall and proposed a contract checkpoint.
- [Plan](prompts/completed/implementation.md)
- [Decision](artifacts/20261219_contract_decision.md)
- 18:37 UTC: independent correctness and security reviewers accepted the
  draft single-JSON design for review. Require no false zeros, independent
  child authorization, restricted log, private, wildcard and symlink cases.
- 18:42 UTC: operator requested comparison of progressive delivery and
  dynamic chunking including batch runs. Replaced the uncommitted buffered
  draft with the streaming revision and repeated both contract reviews.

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

## Local execution, 2026-12-19 UTC

The operator selected streaming after the comparison. Contract checkpoint
`c3fbdc088c9c33d02260162805ecf6aa919b0f6f` followed the 18:52 UTC reviews.
The initial regression failed on missing count cells. Server and template
changes followed the checkpoint on fix/browse-async-counts.

The first browser cancellation trial showed all 100 scans could start after
the client left. Streaming writes can succeed after disconnect on ASGI 2.4.
Added a receive-side check before submitting the next scans. Retest through
Caddy and Chromium showed only the three already submitted scans ran.

- Ran the Browse, Files, sensitive vector, download and dedicated download
  pytest suites against the worktree with SITE_PREFIX=/weppcloud, isolated
  Redis, the repository virtualenv with comrak and multipart installed
  separately, and the locked native parquet_csv_cli build. 370 passed.
- Frontend lint passed. 130 Jest suites (1,148 tests) and 11 Node tests passed.
- The full wctl run-pytest tests --maxfail=1 could not start. A stable
  preflight with --runtime-root /workdir/wepppy confirmed missing comrak
  and native shape and GeoParquet parser provenance in the test image,
  plus Node dependency drift in the donor. Used a separate worktree install
  for frontend verification. Focused Python results above are local.
- Chromium through local Caddy 2.11.2 and Uvicorn used the actual public
  Browse route, template and static assets with an isolated fixture. Held
  climate open, observed first completed count by 288 ms and followed a
  link by 483 ms from navigation. Verified 13,587 real files after release,
  missing and truncated counts, a file-only page and navigation away from
  a 100-folder page. These are local observations.

[Correctness review](artifacts/20261219_correctness_review.md) and
[security review](artifacts/20261219_security_review.md) closed both findings.
The root exception must still exclude dotfiles. The matched route determines
the sensitive-access policy, including when an ordinary config is named batch.

After a clean `wctl --project-dir "$PWD" run-npm ci --legacy-peer-deps`,
reran lint, Jest and Node successfully. A second Chromium run with that
Playwright installation loaded in 166 ms, showed a count by 259 ms and
completed navigation by 527 ms while climate remained blocked. The 100-row
cancellation check passed again. Documentation lint and broad-exception
checks passed. Deployment, production qualification and merge are separate.
