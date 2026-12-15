# Validation tracker

2026-12-15 17:59 UTC. Opened a separate study at 2df8d289a. Retain the earlier review unchanged.

2026-12-15 18:03 UTC. Completed the soil-data-access component pass, 415 live requests. No differences in the selected component fields. The profile check queried 5,608 components in 1,878 units. Reproduced 172 prior positives.

2026-12-15 18:05 UTC. Identified vegetation conflicts, extraction sites, alternative names, incomplete units, absent horizons and buried restrictions. Kept these separate in the audit.

2026-12-15 18:09 UTC. Paired 349 base builds across cold and warm caches. Verified 211 output pairs and all 422 sidecar hashes. A valid base soil can come from a 1% inclusion. Added the selected-component check to the proposed contract. No production edits.

2026-12-15 18:14 UTC. Closed locally. The source SHA-256 matched the service manifest. Regenerated the report and paired file checks. Ruff, documentation lint and staged whitespace checks passed. The [proposed Soils contract](../../ui-docs/contracts/armored-bare.md) awaits a separate implementation decision.
