# MC-01 correctness and user experience review

Independent correctness reviewer, 2026-12-18 UTC, fix/cligen-station-ranking after bfeb5f06b. See the [station contract](../../../ui-docs/contracts/climate-station-ranking-contract.md) and [security review](20261218_security_review.md). The integrator ran tests. Both reviewers inspected the changes independently.

## Failure class and coverage

The shared resolver compared raw catalog feet and terrain meters. Across all 30,885 rows in 2015, legacy, GHCN, AU, Tenerife and Chile, SQLite elevations matched the raw third-line PAR values. This confirms storage semantics. It cannot establish physical accuracy at every site. The standard PAR reader converts feet to meters. Query fallbacks already return meters. US, EU and AU use this resolver. Distance ranking has no elevation term. Mill Creek, regional scores, a missing or NaN value and a failed query are exercised in tests/climates/test_cligen_station_search.py.

List reads previously treated the first result as a new choice. The four search paths now initialize an absent, null or empty choice. Saved IDs survive changes to ranks, shortlist and mode. Service tests cover first and subsequent searches, and E-OBS failure coverage verifies that unavailable weather cannot overwrite the saved station. Flask tests exercise real NoDb writes, explicit selection and reload. Cached read-only requests validate catalog restrictions. Unknown and partial IDs are shown as unavailable. Climate template tests cover the control and Jest checks delayed responses. No user files were rebuilt.

## Findings and verdict

At 23:34 UTC the reviewer required exact active membership for stale cached rows, preservation of Auto on a late GET, regional unit tests and an explicit station POST followed by disk readback. All were added. The meter fallback retains its existing missing/NaN rule. At 23:37:54 UTC the reviewer approved with no open blockers.

The generated Dayton header check uses the actual 2015 station and CLIGEN executable with a temporary synthetic year. It verifies the station, filename and 533 m elevation. No historical weather or hydrograph equivalence is claimed. Already overwritten choices cannot be reconstructed from the dropdown.
