# Replay the outcrop evaporation and runoff experiments

Use WEPPpy at 53f86da4f plus this study. The [original input recipe](../../20261221_outcrop_neighbors/artifacts/reproduce.md) produces PREV, including each 9002 soil, PMET management, slope, climate, runfile, original results and preserved Rust executable. [Coordinates and stations](../../20261221_outcrop_neighbors/artifacts/sites.csv) are keyed by outcrop MUKEY (pair). The [vegetated controls](../../20261221_outcrop_grass_albedo/artifacts/sites.csv) supply the fixed-grade neighbor comparison. The study scratch was /home/workdir/outcrop-mech.IAH0Rm7r. Run in a new private directory. Analysis scripts rewrite this package's CSVs and chart.

## Commands

Use the pinned /workdir/wepp-forest-rs checkout and release 1.2.2. The patches are research instruments for single-plane runs only. Apply cumulatively inside a clean source archive. The scripts copy inputs and run one new process per case. A changed source, binary or climate makes a separate experiment.

```bash
set -euo pipefail
export PREV=/home/workdir/outcrop.oF8F0czv
export D=$(mktemp -d /home/workdir/outcrop-mech.XXXXXXXX)
export A="$PWD/docs/work-packages/20261221_outcrop_evaporation/artifacts"
export PYTHONPATH="$PWD" TMPDIR="$D" MPLCONFIGDIR="$D/mpl"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
V=/workdir/wepppy/.venv/bin/python
echo "622c4e511b047cd33cf7ed80e88becfc0bf798de00d538c1d0e46ed14327c731  $PREV/engine" | sha256sum -c -
mkdir "$D/rust"
git -C /workdir/wepp-forest-rs archive b24cc87199477cc120722b73690288a4e069376e | tar -x -C "$D/rust"
build_study() (
    cd "$D/rust"
    patch -p1 < "$A/$1.patch"
    cargo build --offline --locked --release --bin wepp-forest-rs
    cp target/release/wepp-forest-rs "$D/$2"
)
build_study evaporation experimental
build_study partition instrumented
build_study mineral mineral
for step in run evaluate surface partition mineral compare plot
do
    "$V" "$A/$step.py"
done
```

The original build reused a copy of Cargo's release cache. Binary digests can depend on the build directory and toolchain. The original experimental, instrumented and mineral SHA-256 values in order were

```text
8f6aace903f3e90018b910187668e0b120cb34e7152b2b397a988fc5f8f0d6b1
4590c8fc3a5ded929f532f65a2a54fede44faea39fb71f530be6c9adb20728f0
d8f87ac70694247574781124424ae4cf6380edd2345dc21a273436b210453d9e
```

## Cases and units

The stock engine runs the original pilot (stock_base), ordinary Bare, reduced Kcb, depth, drainage, cover, saturation adjustment and surface conductivity cases unless a scratch intervention is explicitly named. Each plane is 100 m long and 10 m wide. All use the parent's 20% grade, initial saturation 0.75, hourly balance, snow and 100-year CLIGEN sequence.

- [Main matrix](metrics.csv) holds 722 rows. Of these, 76 are parent controls and 646 are new. The 12 factorial treatments cross original or reduced positive soil demand (stock or limited), original or shortened last input depth (short, 400 mm yielding 600 mm runtime) and bottom conductivity of 0.01, 0 or 1 mm/h (base, closed or open). The bottom thickness stays 10,000 mm. Four profiles already had the short depth. The check case repeats the pilot at scale 1. Kcb 0.25 replaces 0.95 in the kcb case. The noadj and cover diagnostics independently set the OFE saturation adjustment to zero or both initial ground covers to 100% (99.9% in event output).
- [Surface screen](surface.csv) contains 152 stock runs. The ks suffix changes only the top 200 mm conductivity input from 10 to 1 or 0.1 mm/h at each Kcb. The number in the name refers to the input. Daily effective conductivity varies with saturation.
- [Flux partition](partition.csv) records 152 instrumented replays. [Mineral bounds](mineral.csv) adds 76 new runs with zero residue interception request. The separate canopy calculation is retained. The scratch scale applies to positive soil demand after accounting for intercepted water and before limiting withdrawal to available water. Any return of excess intercepted water remains unchanged.
- [Summary](summary.csv) has one row for each of 25 cases. Changes and counts compare to stock_base unless a different comparator is named. Counts use strict differences including small changes. Reduction_pct compares mean delivered sediment to the Bare mean. After2 drops years 1–2. Station_delta gives each unique station equal weight.

Fluxes are mm/year. Depth and plant-available capacity (paw) are mm. Keff is mm/h. Event cover is percent. Max_daily_q, min_uptake and min_residue are daily extrema in mm. Sediment export (sed) and gross detachment are t/ha/year. Trace terms use the Rust engine's storm volume per unit width divided by length, return flow, actual plant ET less net canopy loss, canopy interception less carry, positive net soil withdrawal and the remaining Es attributed to intercepted residue. A storm can involve snowmelt. Neither component establishes hydrologic connectivity to a stream.

## Checks

The unscaled research build reproduced daily water, pass, soil, element and storm sediment tables at all 38 sites. Each of 152 instrumented replays reproduced original water and pass file digests. All 228 traces reconstructed daily runoff, Ep, Es and Er. The checks cover 36,524 days per run. Surface and subsurface volumes agree with the daily water balance. The largest absolute annualized residual was under 0.030 mm/year, excluding day one with unknown prior storage. Sediment is the sum of pass concentrations times volume, checked against both event delivery and single-element sediment leaving times width. Divide total kg by 100 years, 0.1 ha and 1,000 kg/t.

Rust references in src/continuous include plant.rs for PMET evaporation and water_use, soil.rs for the 9002 saturation adjustment, remapping and bottom conductivity, and mod.rs for interception, storm volume and return flow. The scratch mineral build leaves the composite cover variable unused in the interception call. The original cover still enters erosion computations. All scratch builds are confined to the study.
