# GW7 · Moving a prepared Forest project to recharge passes

28 December 2026 · Private integration study · [Reader qualification](package.md) · [Plan](prompts/completed/gw7.md)

Use this path only with a staged Forest-RS build. The public 261222 pair
and the ordinary [Forest application contract](../../schemas/forest-native-contract.md)
remain in effect. No model selector, RQ flow, deployment or project
default changes. The staging call consumes a complete set of prepared
hourly v1 controls in a project `runs` directory. A clean project can
start here before its first simulation.

## The change in ownership

The old hill pass carries a groundwater withdrawal. A recharge pass
carries daily bottom drainage in m³. The watershed now decides how much
water resurfaces in the reach and how much emerges below the last reach.
The hill's terminal lateral export still enters the local reach. Never
convert an old withdrawal to recharge or infer the profile from the name
`H1.hbp`.

## Staging example

The [runner](../../../wepp_runner/forest_groundwater.py) expects an
operator-controlled source revision and binary hashes outside the project.
Use a trusted installation directory, a private empty destination, and one
writer per project. The example reproduces the three-reach D2 test with
eight hills and calendar years 0001–0003. The numbers are fixture values.
Supply explicit regional and per-reach parameters for any other case.

```python
from time import monotonic
from wepp_runner.forest_groundwater import Candidate, LegacySnapshot, run

pair = Candidate(router, binary_sha256, source_commit, reader_sha256)
pair.check()
backup = LegacySnapshot.capture(project, approved_bin_dir)  # Existing projects only
settings = dict(
    first_year=1,
    generated_bed=(1e-6, 19.0),
    aquifer={"initial_storage_mm": 6.0, "recession_per_mm_day": 1/6},
    reaches=[
        dict(reach_id=i, drainable_depth_m=0.6, shallow_turnover_days=10.0,
             local_return_fraction=0.8, initial_shallow_fraction=5/6)
        for i in (1, 2, 3)
    ],
    threads=4, deadline=monotonic()+600, cancelled=lambda: False,
)
first = run(project/"runs", versions, pair, **settings)
settings["aquifer"]["initial_storage_mm"] = 0.0
second = run(project/"runs", versions, pair, reuse=True, **settings)
restored = backup.rollback(versions)
```

`project`, `versions`, `approved_bin_dir` and `router` are absolute
`Path` objects. Use the router filename without the hill suffix.
Each run verifies both executable digests, role metadata, live declarations
and the installed wepppyo3 interchange library. The candidate extension
must read the exact 3.0 profile including its producer and day minor.
The sidecars must declare candidate status. Keep the approved release
directory separate. A missing or stale capability stops the launch.

The prepared run files supply the history length, physical filenames,
snow settings and contributing hill IDs. The runner copies admitted inputs
into a private generation and writes v2 controls. It requires hourly
distributed hydrology, Parquet and explicit interval recharge. It removes
the legacy groundwater control, keeps hillslope restrictions and binds
the watershed channel table to the native hydraulic file. Do not use
chemistry, pollutants or the independent TotalWatSed3 recurrence here.

For a project prepared by 261222 the phase and pack names can be absent.
Migration makes legacy RST and the legacy snowpack explicit and preserves
the supplied settling density. For a new hourly pack project set
`precipitation_phase = "harder_pomeroy_hourly"` and
`snowpack_model = "single_layer_hourly"` under `[inputs.snow]` and omit
legacy `ssd`. The fixture exercises both paths.

Use `generated_bed=(erodibility, critical_shear)` only for the
[WEPPpy-generated 7778 profile](../../../wepp_runner/channel_soil.py).
The staged soil must match the producer bytes for those values. WEPPpy
then writes `pw0.channel.sol` with an inactive footer and preserves the 200 and
400 mm horizons. A hill that references the original soil file keeps its
restrictive layer. Set `generated_bed=None` for supplied soil. The file
passes through unchanged and the router rejects an active restriction.

## What to retain and verify

After a full run, `versions/current` selects a directory with the v2
controls, original writer output, verified passes and accepted reports.
The [native reader](../../../wepp_runner/forest_recharge.py) checks every
hill, including all days, before publication. Both daily projections must
agree. Retain `passes/H.recharge.json`, all passes, their projections and
the directory identified by `hill-owner`. A reroute uses the same files
and creates a separate report generation. A changed hill input, history
or writer requires a fresh run from the first day. Reroute with changed
watershed settings from the beginning too. A prior checkpoint refers to
its own routing inputs.

Read `output/groundwater-summary.json` for history totals and peaks.
[Report validation](../../../wepp_runner/groundwater_reports.py) checks
the watershed key, final checkpoint, report schema and row counts.
The daily and interval gauge tables distinguish routed water from water
at the gauge. Use the reach ledger to examine local recharge, intake and
spill. Concentration uses total exported kg times 1,000 divided by gauge
m³ and is null with no water. No subset can claim the common aquifer.

The old project stays in place. For rollback, retain the snapshot and
the original installation through evaluation. Rollback checks the
approved binary pair, original inputs, hill generation and all original
outputs before removing the private selection. Keep all version directories
until no reader depends on them. This manual workflow assumes stable
prepared inputs and single-writer access. Shared project scheduling and
automatic retention policies remain outside this study.

## Reproduce

The sibling Forest-RS checkout owns the GW2 schema and GW6 simulation
fixtures. From its root run the GW7 script with a completed GW6 directory,
this checkout, the clean wepppyo3 checkout at `190f86a` and a new scratch
path. See `docs/work-packages/20261228_groundwater/gw7/README.md`
in Forest-RS for build provenance, exact invocation and results.
