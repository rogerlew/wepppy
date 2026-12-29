# GW3 consumer qualification

28 December 2026 UTC. Forest-RS owns the campaign and immutable GW2 suite at
6dcb3050, docs/work-packages/20261228_groundwater/gw2/manifest.json.

## Compatibility and regression plan

Qualify a separate internal consumer before any runner can request HBP 3.0.
Keep current HBP withdrawal APIs, installed binaries, defaults, H.reporting.json
and TotalWatSed3 unchanged. Limit testing to disposable generations.
Preflight role declarations before launching work. Use the packaged extension
to validate original bytes and produce typed daily projections. Bind each digest
and publish only a complete generation. Exercise missing, stale, malformed,
mixed and swapped inputs with a prior generation present. Verify the old
generation survives failure and test the all-dry case. Do not enable a writer,
deploy binaries, change NoDb or perform groundwater calculations.

## Evidence and handoff

Record the test procedure, results and unqualified deployment steps in the
Forest-RS groundwater package. Installed production roles remain unavailable
until producer, watershed and deployment qualification.

Completed 2026-12-28 22:30 UTC. The [tracker](../../tracker.md) records
the isolated readback and the limits of this qualification.
