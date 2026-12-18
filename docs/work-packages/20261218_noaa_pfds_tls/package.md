# NOAA Atlas 14 worker TLS recovery

Opened 2026-12-18 UTC. WEPPcloud operations owns this temporary production mitigation. Restore verified Atlas 14 data for new climate and legacy debris-flow requests on default and batch workers on wepp1 and wepp2. Preserve the existing optional climate behavior, all roots, worker identity and jobs. No historical backfill, release or host trust changes.

Security impact is high because worker HTTPS verification uses this bundle across destinations. Dedicated security and correctness reviews are required. Success requires fresh parsed data, negative TLS checks, intact worker registrations, a bounded rollback and eventual removal. See the [tracker](tracker.md) and [ExecPlan](prompts/active/implementation.md).

## Diagnosis and scope

The PFDS endpoint at `https://hdsc.nws.noaa.gov/cgi-bin/new/cgi_readH5.py` presented only the NOAA leaf. Python Requests raised `SSLCertVerificationError: unable to get local issuer certificate`. This can leave climate comparisons unavailable even when the climate job succeeds. The [native client](../20260529_noaa_atlas14_pfdf_removal/package.md) and [bounded retry](../20260429_noaa_atlas14_retry_backoff/package.md) remain intact. More retries cannot supply the issuer.

## Decision and removal

At the operator's request we restored the missing intermediate on four live containers. The same CA bundle serves other HTTPS destinations. The installation preserves all existing roots and verifies the issuer against an existing trusted root. A shell-only override cannot reach the running processes. Atomic replacement allows concurrent readers to see a whole file without interrupting work. No server certificate pin, permanent trust setting, application exception or additional dependency was introduced.

Use the [operator procedure](../../infrastructure/noaa-pfds-worker-tls.md) for diagnosis, staging, guarded installation and rollback. See [production receipts](tracker.md#production-receipts) for the specific targets. Review by 2026-12-25 UTC or at the next recreation, whichever comes first. Remove when the original bundle alone supports the workflow. Reassess any recurrence on its own evidence. Closure requires retirement and independent review.
