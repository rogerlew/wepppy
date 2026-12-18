# Atlas 14 recovery tracker

2026-12-18 20:29 UTC. All four production probes failed with a missing issuer. Restore and verify one container at a time under the [ExecPlan](prompts/active/implementation.md). Operations owns removal after NOAA repairs the chain.

2026-12-18 20:32 UTC. The live wepp1 default canary passed with a timestamped original. A shell environment override would miss the running worker pool, so the mitigation uses a same-directory atomic rename. Request verification remains enabled.

## Production receipts

On 2026-12-18 UTC both /workdir/wepppy checkouts reported `32d8efa320e54a017a879e7b6a1c09d670e8b478`. All four running containers used image `sha256:138c93fa260e9d172b41f7f85037e8a852df9b71f8c4d5be17ffd4abba2dd0d1`. Probes ran as 1002:130. Root wrote only the checked bundle and its rollback copy in each container. Backups are named `cacert.pem.noaa.<suffix>` alongside `/opt/venv/lib/python3.12/site-packages/certifi/cacert.pem`.

| Host | Service | Container | Backup suffix | Verified UTC | Registrations before and after |
| --- | --- | --- | --- | --- | --- |
| wepp1 | rq-worker | 5a62a2f1ff0c | 20261218T203146Z | 20:32:04 | 6 |
| wepp1 | rq-worker-batch | c0c8bef3b8f0 | 20261218T203212Z | 20:32:29 | 4 |
| wepp2 | rq-worker | 72f1d67846b5 | 20261218T203239Z | 20:32:53 | 6 |
| wepp2 | rq-worker-batch | 792f1738c872 | 20261218T203255Z | 20:33:10 | 4 |

| Object | SHA-256 |
| --- | --- |
| Original and each backup | `d87887200c9a705dccc937b9b83b5e67e47024c4a4b7f9dd15700c72e0f55453` |
| DigiCert Global G2 TLS RSA SHA256 2020 CA1, DER | `c8025f9fc65fdfc95b3ca8cc7867b9a587b5277973957917463fc813d0b625a9` |
| Original plus newline and issuer PEM | `66f4434bc8c4963cdd3cee50941dfe60a1073fead607f1fe207c64f1718dbd47` |

At 20:31 UTC each temporary candidate verified to DigiCert Global Root G2 and returned the expected intensity row. Each live verification used the climate export service and report reader, the legacy depth client and a negative hostname check. At 20:33 UTC every saved original still failed and each active probe returned HTTP 200 with quantiles. Starts remained on December 13 at 19:11 UTC on wepp1 and 19:14 UTC on wepp2. The shared RQ registries showed zero default and two batch entries at preflight and postflight. No job ID was targeted or replayed.

At 20:34 UTC the consolidated [runbook](../../infrastructure/noaa-pfds-worker-tls.md) probe and verification passed again on wepp1 default. Forest rehearsal restored an isolated copy at 20:35 UTC. See [correctness](artifacts/20261218_correctness_review.md), [security](artifacts/20261218_security_review.md) and [procedure and QA evidence](artifacts/20261218_qa_review.md).

## Open work

Operations owns the original-bundle probe by 2026-12-25 UTC or the next recreation, whichever comes first. Replacement containers lose this change. Confirm the normal download before retiring, record retirement per worker and obtain independent review before closing. No persistent deployment change, historical run recovery or automatic monitoring was requested.

Documentation validation used the worktree's wctl2 entry point because the installed wrapper resolves the main checkout. All eight changed Markdown files passed. The spelling preview showed only unrelated historical text on the project board.
