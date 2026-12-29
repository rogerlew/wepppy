# Forest GW7a production integration

## Compatibility and regression plan

Make daily recharge the default for new eligible projects using a verified GW7a pair. Keep the approved historical pair, prepared v1 source inputs and previous selected outputs intact. Require HBP 3.0 for all hills of a new generation. Rebuild every hill when migrating from 2.x. Preserve the validated hill identities across changes limited to watershed inputs.

Use watershed v3, channel groundwater v2 and the v2 gauge, interval and restart identities. Retire the GW7 regional return table. Deep seepage is a permanent stream loss. Compare the ledger, routed water, gauge, concentrations and restart checksums. Reject obsolete identities and mixed passes before selecting results. Exercise the actual generated controls and interchange artifacts in a private installation. Verify clean generation, reuse and rollback. No binary publication or deployment.

## Using the prepared-project runner

[Application contract](../../schemas/forest-native-contract.md) · [Runner](../../../wepp_runner/forest_groundwater.py) · [Reader](../../../wepp_runner/forest_recharge.py) · [Reports](../../../wepp_runner/groundwater_reports.py)

Use the pinned executable, sidecars and native reader from a trusted installation. The adapter consumes complete hourly v1 source controls and writes new controls into a private generation. The older GW7 invocation with an aquifer argument has been retired.

```python
from wepp_runner.forest_groundwater import Candidate, LegacySnapshot, run

pair = Candidate(router, binary_sha256, source_commit, reader_sha256)
options = dict(
    first_year=first_year,
    generated_bed=(erodibility, critical_shear_pa),
    threads=threads,
    deadline=monotonic_deadline,
    cancelled=is_cancelled,
)
generation = run(source_runs, private_versions, pair, **options)
```

- Leave `reaches` out to use Forest's allocation over verified hill area and mapped reach footprints. The trial defaults are 100 mm basin-equivalent storage, 30-day turnover, full local return and empty stores. Explicit `reaches` must be complete and in reach order. Each row contains `reach_id`, `drainable_depth_m`, `shallow_turnover_days`, `local_return_fraction` and `initial_shallow_fraction`. Omit the retired regional aquifer table.
- Use the generated bed declaration only for the known synthetic 7778 soil. The adapter compares the full source bytes before deactivating its restrictive footer in a separate channel copy. Pass `generated_bed=None` for a supplied, compatible channel profile. Keep every hill restriction unchanged.
- A fresh generation retains Forest defaults for missing snow settings. To migrate an existing 261222 project, capture `snapshot = LegacySnapshot.capture(project, legacy_binaries)` first and include `migrate_261222=True` on the initial call and subsequent reroutes. This preserves the old phase and pack pair when unspecified. Always rebuild all passes from day one on migration. Record the original selection separately.
- Use `reuse=True` only for watershed-only changes within a verified generation. A hill edit, writer change or stale pass requires regeneration. Restore the original project with `snapshot.rollback(private_versions)`. Rollback verifies all original inputs, outputs and the installed historical pair before withdrawing the candidate pointer.

The watershed calculation uses daily local springs and queued spill. Deep seepage never returns to the gauge. The v2 summary reports cumulative loss, terminal deep storage, routed and gauge volumes, peaks, sediment and flow-weighted concentration. Zero-water cases retain a flag. The reach ledger remains v1. The routing cache, interval and gauge reports and restart use v2. The hill identity and reporting projection stay unchanged. A v2 watershed or channel v1 input must be regenerated.

## Acceptance

The Forest-RS GW8 private replay at `831319f3` matched a clean generation with a migration at identical settings, rejected mixed profiles, stale reports, edited hills, wrong binaries and an altered backup. A watershed-only return-fraction change reused eight passes. Full rollback and a fresh historical replay reproduced all 82 files. The separate new project used the default reach allocation. All 146 runner tests passed. No public release, deployment or NoDb selection change.
