# Armored Bare implementation

**Local pilot complete. Deployment unqualified.** Opened 2026-12-15 21:14 UTC. Implemented the [Armored Bare control contract](../../ui-docs/contracts/armored-bare.md) for project authors and Disturbed users. Both flags default off. Existing projects keep their saved preferences. See the [tracker](tracker.md).

The public submission handler received a high-impact review. No change to permissions, filesystem authority, service or queue topology. See the [security review](artifacts/20261215_security_review.md) and [correctness review](artifacts/20261215_correctness_review.md). The complexity budget is the existing configuration, controllers, soil source, assets and build workflow. No new dependencies or deployment.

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

The [plant-water experiment](artifacts/plant_response.csv) adds readback of daily H.wat.parquet plant (Ep), soil (Es) and residue (Er) fluxes. Use the same commands with plant_response.patch and compare against plant_response.csv. The sparse series varies initial canopy percent at leaf area index ceiling 0.1 and standard PMET Kcb 0.95. Other rows retain the Blackwood study Kcb 0.65. See [ADR-0179](../../adrs/ADR-0179-armored-bare-pilot.md) for the tradeoff and input values.

## Prepared inputs and reversal

The [paired model outputs](artifacts/pilot_replay.csv) use the current management catalog and a single refreshed, verified SSURGO base profile for MUKEY 1652136. The older sensitivity runs above changed individual parameters on the archived Blackwood setup. Use this paired comparison to evaluate the implemented management.

| H547, 1980–92 | Sediment delivered (t) | Runoff (m³) | Plant transpiration (mm/year) | Soil evaporation (mm/year) |
| --- | ---: | ---: | ---: | ---: |
| Clean Bare | 1,104.64 | 713,326 | 242.45 | 65.31 |
| Armored Bare | 33.60 | 662,711 | 14.54 | 265.55 |
| Restored Bare | 1,104.64 | 713,326 | 242.45 | 65.31 |

Of 586 Blackwood hillslopes, one qualified. On H547 (TOPAZ 2871), 46 of 62 aligned 30 m cells carried both Bare and the original survey unit. Its major component 28362193 accounts for 90% of the map unit. The assignment covers 5.58 ha. Disturbed retained the remaining land uses. Only the prepared H547 inputs were run through the model. Over 13 years, sediment delivery fell 97.0% to about 0.46 t/ha/year. Plant transpiration fell 94.0%. Runoff fell 7.1% even with the same 10 mm/h upper-layer conductivity. The shift towards soil evaporation warrants a water balance check before transfer. The 25 October 1991 event still delivered 687 kg.

Sediment here is net hillslope delivery, computed as detachment less deposition. This test does not demonstrate zero local detachment, constant rock cover, field accuracy or routed watershed benefit. Initial surface protection and the Kr reduction may count some protection twice. Keep the pilot off by default.

### Survey limits

The [service validation](../20261215_armored_bare_validation/package.md#what-the-live-service-verified) compared all 331,762 map units through Soil Data Access with the same release on disk. It found no differences across the returned component fields. The service lacks some required attributes. Use the release-bound local screen plus actual supplier provenance. See [misses and false alarms](../20261215_armored_bare_validation/package.md#misses-and-false-alarms) for mixed complexes, quarry names, buried rock and missing surface descriptions. These are screening disagreements without field truth.

The [cover-independent recheck](../20261215_armored_bare_landuse/package.md#recheck-of-soil-evidence) retained 193 candidates, including 21 missed by the old name prefix. Five built different components and 31 produced no valid soil. Only 157 had matching profiles. Survey vegetation never vetoes a soil finding. The packaged CSV is the ordered projection of [outcrops.csv](../20261215_armored_bare_landuse/artifacts/outcrops.csv) onto mukey, cokey, pct, r, br and at_zero with a header and LF line endings. All rows and all preexisting keys and values in the 16 catalog files were checked against the study and checkpoint respectively. Future releases need a fresh source comparison and evidence digest.

### Reproduction

Use the original Blackwood archive, the [prior validation build](../20261215_armored_bare_validation/package.md) directory containing 1652136.sol and its provenance, the pinned Rust executable and the local hydro study cited above. The scripts require those external inputs. Run from the candidate checkout with a disposable local Redis server. The reconstruction copies project data to private scratch, updates legacy module paths there, refreshes managements and drops derived soil summaries before each pass. It enters at the soil completion event with retained original assignments and the verified base profile. It does not download new survey data or submit a live queue job.

```bash
set -euo pipefail
i=docs/work-packages/20261215_armored_bare_implementation
scratch=$(mktemp -d /workdir/armored-check.XXXXXXXX)
py=/workdir/wepppy/.venv/bin/python
export PYTHONPATH="$PWD" REDIS_HOST=127.0.0.1
export REDIS_PORT=$("$py" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
redis-server --bind "$REDIS_HOST" --port "$REDIS_PORT" --save '' --dir "$scratch" --logfile "$scratch/redis.log" &
server=$!
trap 'kill "$server"' EXIT
sleep 1
"$py" -u "$i/artifacts/rebuild.py" "$BASE_PROFILES" "$scratch" >"$scratch/rebuild.log" 2>&1
"$py" "$i/artifacts/replay.py" "$FOREST_BINARY" "$(head -1 "$scratch/rebuild.log")" >"$scratch/results.csv"
cmp "$scratch/results.csv" "$i/artifacts/pilot_replay.csv"
```

[Rebuild](artifacts/rebuild.py) checks detached project state, area summaries, generated profile and management parameters, PMET identity and clean-off versus restored files. [Replay](artifacts/replay.py) checks the archive reference, all 4,749 days per case and restored results. Input equality excludes only the generated soil build date. The PMET and management files matched byte for byte.
