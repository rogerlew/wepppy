# GridMET point acquisition through public THREDDS

Opened 2026-12-08 UTC. Climate users and operators need complete daily records when the single-location API exhausts retries. Job 28bb5889-5e17-444a-8454-f17ac7cf82a5 failed during supplemental Daymet wind acquisition. Independent wind and precipitation point requests returned HTTP 500 while public THREDDS returned daily records.

## Scope and acceptance

Cover precipitation, wind and full-series point acquisitions. Preserve dataframe columns, units, calendars and downstream calculations. Validate an actual fallback result against source observations, including packed values. The spatial downloader already uses THREDDS. MACA uses separate datasets and is outside this GridMET package.

The complexity budget permits existing HTTP, climate decoding and admission dependencies. Security impact is high because point acquisition now contacts a second endpoint. Use fixed public endpoints, bounded reads, redacted failures and existing permits. See the dedicated security review in the package artifacts. Operators can observe a fallback warning and any terminal acquisition failure per job. The fallback is permanent. Reverting the feature restores primary-only behavior.

See [tracker](tracker.md) and [GridMET admission contract](../../schemas/gridmet-redis-admission-contract.md).

## Delivery and qualification

Implemented on `feat/gridmet-thredds-fallback`. Live acquisition and the downstream WEPP climate artifact passed local qualification. [ADR-0172](../../adrs/ADR-0172-gridmet-point-fallback.md) records the source and unit decisions. See the [correctness review](artifacts/20261208_correctness_review.md), [security review](artifacts/20261208_security_review.md), [weather parquet](artifacts/gridmet_2020-2020.parquet) and [compressed WEPP climate file](artifacts/gridmet.cli.gz). The broad-suite environment gate remains open.
