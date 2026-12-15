# Armored Bare implementation

Opened 2026-12-15 21:14 UTC. Execute the approved portions of the [Armored Bare control contract](../../ui-docs/contracts/armored-bare.md) for project authors and Disturbed users. Preserve existing controls and behavior when absent. Verify generated outputs for any model change. See the [tracker](tracker.md).

Classify changes to the public submission handler as high impact for review. No change to permissions, filesystem authority, service or queue topology. Complete a dedicated security review before closing any such change. The complexity budget is the existing configuration, controllers, soil source, assets and build workflow. No new dependencies or deployment.

## Blackwood pilot decision evidence

For the one Blackwood hillslope with a joint majority of mapped Bare and qualifying rock, [H547 model results](artifacts/blackwood_547.csv) show how much the experimental parameters matter. Over 1980–92, moving from the current template to one tenth of Bare rill erodibility (Kr) reduced modeled delivery from 954 to 104 tonnes while preserving surface volume. Adding 90% initial rill and interrill cover reduced it to 35 tonnes. Setting the first-layer input conductivity to 60 mm/h as well reduced delivery to 18 tonnes and runoff volume from the baseline 616,019 to 442,519 m³. These interventions can compound protection. Initial generic cover cannot establish permanent rock cover. The experiment compares scenarios without changing WEPPpy defaults or establishing field accuracy.

This is a hillslope-only sensitivity study in private scratch using the [original method](../20261215_armored_bare/package.md). The local Rust executable changed since the original study. A private copy with the hash pinned in the [study patch](artifacts/h547.patch) reproduced all four shared H547 cases within relative tolerance 1e-9 for sediment, surface volume and 25 October 1991 delivery. All six trials included 4,749 daily rows. No claim of source equivalence or watershed routing is made. Reproduction requires that exact binary and the original study inputs.

```bash
set -euo pipefail
i=docs/work-packages/20261215_armored_bare_implementation
b=docs/work-packages/20261215_armored_bare/artifacts
scratch=$(mktemp -d /workdir/h547.XXXXXXXX)
patch -s -o "$scratch/replay547.py" "$b/replay.py" < "$i/artifacts/h547.patch"
PYTHONPATH="$PWD" /workdir/wepppy/.venv/bin/python -B "$scratch/replay547.py" \
    /workdir/wepp-forest-rs/target/release/wepp-forest-rs > "$scratch/547.csv"
cmp "$scratch/547.csv" "$i/artifacts/blackwood_547.csv"
```

The [plant-water experiment](artifacts/plant_response.csv) adds readback of daily H.wat.parquet plant (Ep), soil (Es) and residue (Er) fluxes. Use the same commands with plant_response.patch and compare against plant_response.csv. The sparse series varies initial canopy percent at leaf area index ceiling 0.1 and standard PMET Kcb 0.95. Other rows retain the Blackwood study Kcb 0.65. See [ADR-0178](../../adrs/ADR-0178-armored-bare-pilot.md) for the tradeoff and input values.
