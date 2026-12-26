# Station search security review

Independent reviewer station_perf_integrity, 2026-12-23 UTC. The author recorded the disposition. High relevance due to reachable station list reads, project filesystem access and persisted observations. Reviewed base 702316f63, approved contract 4c04a1564, implementation 2811f0940, DEM checkpoint 475dd3647 and ensuing changes. Both checkpoints precede their implementation. See [correctness coverage](20261223_correctness_review.md) and the [tracker](../tracker.md).

## Boundaries and findings

- No new route parameters, auth, session, CSRF, role, shell, credential, external endpoint, network scope or deployment changes. Existing rendering and read-only behavior remain in place.
- Ron owns the terrain path. Existing project GeoTIFFs, symlinks and trusted cropped VRTs remain supported. The code projects the centroid and reads one cell. Test fixtures cover valid files, corrupt bytes, masks and unsupported band metadata. DEM read warnings now report only the exception type to avoid disclosing VRT paths or URLs.
- The bounded shared cache contains immutable bundled catalog data only. Per-project observations contain the point, time, source and numbers. No selected markup, project path or credentials enter the shared cache. New writes stay under the Climate lock. Missing and older records refresh normally.
- Review identified boolean and array coordinate hazards. Strict point, source, elevation, time and monthly series checks now prevent ambiguous equality or reuse of invalid records. Real route tests cover changed sources and persisted state. The optional field adds no deserialization format.

## Verdict

Pass for the reviewed implementation. No open high, medium or low findings. Static review supplemented by author-run tests. Existing project raster trust and provider availability remain operational dependencies. Retain source validation or revert both server changes together on rollback. No production approval or deployment implied.
