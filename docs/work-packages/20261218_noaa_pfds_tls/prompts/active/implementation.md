# Restore verified Atlas 14 downloads in the running workers

## Purpose / Big Picture

Restore optional NOAA rainfall comparisons for fresh climate builds while preserving certificate verification. Read back a real download from each affected WEPPcloud queue container. Maintain this plan and tracker under docs/prompt_templates/codex_exec_plans.md until the temporary intervention is retired.

## Progress

- [x] 2026-12-18 20:29 UTC. Reproduced the missing issuer on wepp1 and wepp2 in both default and batch containers.
- [x] 2026-12-18 20:32 UTC. Verified all four temporary bundles under UID 1002 and the wepp1 default canary including report readback, legacy depth and wrong-host rejection.
- [x] 2026-12-18 20:33 UTC. Verified both default and both batch containers and all 20 registrations. Original-only probes still failed.
- [x] 2026-12-18 20:36 UTC. Recorded the workflow, tested isolated rollback and reran the live verification from the guide.
- [ ] Retire once the original bundle alone validates NOAA.

## Surprises & Discoveries

Forest proved that the missing intermediate alone restores the request. Production uses Requests 2.33.0 with no preloaded adapter context or CA override. Each running container has its own root-owned certifi file.

## Decision Log

On 2026-12-18 UTC Codex scoped the authorized mitigation to four affected wepp.cloud containers. An environment change in an exec shell cannot update running workers. Replace their existing CA file atomically with a verified copy plus one intermediate to avoid a restart or loss of concurrent reads. Keep the original for removal. Leave dedicated queues, host stores, images, development, and other applications unchanged.

## Context and Orientation

The NOAA Precipitation Frequency Data Server (PFDS) supplies rainfall tables to wepppy/climates/noaa/atlas14.py and wepppy/climates/noaa_precip_freqs_client.py. Missing issuer certificates prevent Python Requests from verifying HTTPS. Certifi provides its certificate authority (CA) bundle. The approved action changes only that file inside each running worker.

## Plan of Work and Concrete Steps

From /workdir/wepppy on each host, confirm hostname, pwd, wctl docker compose ps and the identity of rq-worker and rq-worker-batch. Use wctl docker compose exec -T SERVICE python -B - to inspect requests.certs.where() and test atlas14.download(38.94443, -120.07724, parent=temporary_directory). Check the chain with openssl s_client -showcerts -connect hdsc.nws.noaa.gov:443 -servername hdsc.nws.noaa.gov </dev/null. Stop on any different cause.

First validate the DigiCert Global G2 TLS RSA SHA256 2020 CA1 certificate against the original Global Root G2 and verify a temporary combined bundle. Then save the complete original and replace only the checked regular file via a same-directory rename on wepp1 default. Repeat after successful checks on wepp1 batch and then wepp2. Record the exact repeatable procedure, checksums and results in the package and operator guide.

## Validation and Acceptance

Require verified HTTPS, a new CSV with 19 durations and 10 recurrence intervals, meaningful values, preserved rejection of wrong hostnames and live registrations with unchanged start times. Check legacy depth retrieval. No job replay or changes to existing projects.

## Idempotence and Recovery

Skip a healthy baseline or already mitigated container. On failure restore only the matching saved original over the known replacement, using an atomic rename. Recheck the original against NOAA before retirement or at the next recreation. Reassess changed issuers or images.

## Outcomes & Retrospective

At 20:33 UTC each live worker container returned the NOAA table and rejected a wrong hostname. The unmodified bundle still failed. The workaround is deployed and environment validated. No user project was rebuilt. The operator reviews are recorded, with independent review pending. A normal recreation will lose the mitigation.

## Artifacts and next action

Use [production receipts](../../tracker.md#production-receipts) for exact identities, stamps and hashes. From /workdir/wepppy on the named production host follow [the operator procedure](../../../../infrastructure/noaa-pfds-worker-tls.md) to load the inspected service and recipe. Run worker_tls_step probe with its backup suffix. Once the original passes both the probe and the full service-user check, run worker_tls_step restore with that suffix, then worker_tls_step verify. Record each result and compare the Redis worker registrations again. If the container was recreated, test the new pristine image directly. Reassess the issuer and baseline on a recurrence. Operations reviews by 2026-12-25 UTC or next recreation, whichever comes first.

Revision 2026-12-18 UTC. Opened for the operator-approved temporary intervention and repeatable procedure.

Revision 2026-12-18 20:36 UTC. Added production readback and retirement checks because the issuer is still missing upstream.
