# Hillslope 25 tracker

- 2026-12-26 03:28 UTC. Confirmed the archive and fixture match, the installed module matches native main and ADR-0092 applies. [Execution plan](prompts/active/implementation.md) opened.
- 2026-12-26 03:36 UTC. Project replay complete. WEPPpy validation and integration pending.

## Conformance and compatibility plan (2026-12-26 03:32 UTC)

The [existing temperature contract](../../schemas/prism-spatialization-temperature-contract.md#required-evidence) requires readback of the revised hillslope input consumed by WEPP. The unchanged [historic Multiple contract](../../schemas/prism-historic-climate-contract.md) also requires per-hillslope offsets. The replay generated the correct file but immediate preparation selected id105708.cli for all 61 hillslopes. Parquet supplies integer TOPAZ IDs. Climate.sub_summary and Climate._ expect the persisted string form. This is a conformance repair. No formula, persisted key, file name, error policy or authority changes.

Normalize keys when building both file maps. Keep worker and geospatial IDs unchanged. Check integer and legacy string input, eager lookup and reloaded state, prepared bytes and fresh daily model output. Cover the same assumption in DEP NEXRAD, mod, Daymet and gridMET builders. EDDE, nearest PRISM and uploaded revisions already stringify IDs. Scaling carries existing keys forward. Absent maps and single-climate defaults remain unchanged.

## Results

- 2026-12-26 03:32 UTC. [Native PR 9](https://github.com/wepp-in-the-woods/wepppyo3/pull/9) merged. Verified the Python wrapper and shared object in WEPPpy's existing Linux py312 installation against merged main. Both already matched. No release refresh or unrelated vendor changes. Rust crate tests passed 24/24 with offline resolution and Python climate tests passed 22/22. The clean native checkout has no tracked Cargo.lock, so an initial locked invocation could not resolve dependencies.
- 2026-12-26 03:33 UTC. Regression before implementation returned the station for the integer ID and the correct revision for a string ID. The peer test also exposed integer map keys.
- 2026-12-26 03:34 UTC. [Project review](artifacts/20261226_correctness_review.md) passed all 61 mapped files and fresh H25 output. Independent decimal readback confirmed the temperatures. Broad exception count unchanged.
