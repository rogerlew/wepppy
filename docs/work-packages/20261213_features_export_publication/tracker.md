# Features Export publication tracker

## Progress

- [x] 2026-12-14 00:28 UTC — Identified three related hotspots at base `0dc39b516ba032c4423857f3b865e49e8e4bc88f`. Lizard reports complexity 30 for resolution, 28 for co-creation and 18 for publication.
- [x] 2026-12-14 00:30 UTC — Verified 34 baseline cases before service edits. Receipt `712e9435926248d3813f82348837cb57`.
- [x] 2026-12-14 00:32 UTC — Extracted metadata handling and passed 250 focused tests with no skips. Receipt `c0c112344fa74bfebc0f8f7cce68bf7a`.
- [x] 2026-12-14 00:34 UTC — Recorded [validation results](artifacts/validation.md) and updated the service guide.

## Decisions

2026-12-14 00:28 UTC — Keep download lookup and publication selection distinct. An existing download first follows its recorded cache key. Publishing selects the most recent compatible binding. Companion generation must independently verify current inputs, while a historical download may survive source removal.

2026-12-14 00:34 UTC — Local validation covers native conversion and download selection. The repository suite requires a climate runtime that accepts `raw_tdmean_c`. The same unrelated failure predates the package. Leave that dependency and the associated tests unchanged.

## Handoff

The [completed plan](prompts/completed/implementation.md) covers baseline `7f8bd2100` and implementation `55ff571e5` on `refactor/features-export-publication`. The [service guide](../../../wepppy/nodb/mods/features_export/README.md#service-internals) describes the new module boundary. The contract remains unchanged. Remote integration and release are separate.
