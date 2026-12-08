# Security review of the GridMET THREDDS fallback

## Scope and triage

Codex security reviewer, 2026-12-08 UTC. Reviewed the candidate on `feat/gridmet-thredds-fallback` based on `52d2be9e0`, specifically `gridmet/thredds.py`, `gridmet/acquisition.py`, the three public point callers, and the fallback and admission tests. The additional outbound request path makes this a high-impact review under the work-package policy. The threat model covers caller-controlled locations, unavailable providers, redirects, malformed remote data, concurrent acquisitions, and private query coordinates. The worker relies on its existing TLS trust store and installed NetCDF readers. [Contract](../../../schemas/gridmet-redis-admission-contract.md#single-location-thredds-fallback)

## Surface checks

| Surface | Evidence and disposition |
| --- | --- |
| User state and error handling | The public entry points share the same fallback. A primary success returns directly. The fallback handles retry exhaustion. Terminal HTTP and Redis admission errors propagate. Optional admission remains valid. Malformed or missing source data produces an acquisition failure before the function returns any series. |
| Authentication, sessions and secrets | This is a worker HTTP client. Existing project access, browser routes, CSRF, queue authentication and secret mounts are outside the change. The new request supplies a constant referer and media type. |
| Input, destination and output | A fixed HTTPS origin and an internal eight-variable mapping determine every fallback path. Numeric bounds and dates form encoded query parameters. Redirects are disabled. Operators receive status, variable and attempt information. Requests exceptions that may include the query URL are suppressed from the exhausted-error traceback. |
| Filesystem and artifacts | The decoder writes a private, automatically named temporary file and closes it on success and ordinary exceptions. A caller supplies no path. The fallback publishes a complete in-memory result through the existing climate writer. The public source subset is temporary decode input. Existing project output visibility and archive policy continue to apply. |
| Worker and concurrency | Acquisitions are sequential within a request. Each network attempt holds the existing point permit when configured. The connection closes before permit release and parsing. Errors bypass recursive fallback. RQ enqueue sites and Redis schemas are outside the change. |
| Network resource bounds | Each variable has up to three attempts, with 10-second connect and 60-second read timeouts and a 32 MiB streamed payload limit. An eight-variable acquisition can add up to 24 fallback attempts. Each unsuccessful acquisition stops at its first exhausted variable. |
| Dependencies, CI and tooling | The scientific readers and HTTP library are already present. The change adds no build workflow, package, host privilege, token or agent tool. |
| Integrity and observability | Date, field shape, units, packing, cell distance and masked data are checked before the dataframe is exposed to its consumer. The job log identifies entry into fallback and terminal failures. Existing primary-only behavior can be restored by reverting the feature. |

## Findings and verification

The review requested validation of finite point coordinates and a nonempty date range before network dispatch, and validation of spatial axis sizes before array reads. This avoids ambiguous cell selection and prevents an oversized axis from allocating an array before its five-cell limit is checked.

Directly decoded an actual THREDDS wind-speed response for January 1–2, 2020. The values were 7.3 and 4.6 m/s. Removing 96 trailing bytes produced `GridMetPayloadError`. An isolated temporary directory contained zero residual files after both calls. The focused suite receipt `467418cb72384fd7857e0948d49ece33` covers the shared byte limit, timeouts, admission, malformed NetCDF rejection and successful fallback. Security verification is separate from scientific and deployment acceptance.

## Verdict and sign-off

Pass. The candidate now checks the spatial dimensions before reading the axes. Direct calls with a NaN longitude and an inverted date range returned the corresponding explicit acquisition errors. The regression test also checks a latitude outside the valid range and fails if any case reaches the HTTP transport. All review findings are resolved. The provider receives the requested spatial and temporal extent over TLS, as required to return point data. Codex security reviewer signed off on 2026-12-08 UTC. The package owner retains release authority.
