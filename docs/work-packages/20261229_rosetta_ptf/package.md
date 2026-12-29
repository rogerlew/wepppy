# Rosetta for Forest-RS and WEPPpy

Verified locally 29 December 2026 · Awaiting WEPPpy review

The [native extension](https://github.com/wepp-in-the-woods/wepppyo3/commit/9a3b669cb6fda8afb36c900f1d3eba4262f4236c) estimates missing properties in the original survey batch. The WEPPpy adapter no longer calls Python for each missing estimate, caches results or resubmits map units. Existing Python soil builders, Disturbed overrides, serialization and campaign generators use the Rust wheel. The operator requested a published native task branch with WEPPpy held locally.

Read the [survey contract](../../schemas/forest-rs-soil-producer-contract.md#native-rosetta-estimates), [installation notes](../../../docker/README.md#rosetta-installation), [tracker](tracker.md) and [security review](security.md). The [implementation plan](prompts/completed/implementation.md) records the acceptance criteria.

## Dependency decision

There was no prior Rosetta entry in the dependency registry. The WEPPpy stack already uses the same author's Python reference. The owned survey kernel lacked the trained estimator. Calling the published Rust library avoids duplicating its weights and normalization, removes the DuckDB lookup from the live path and preserves the existing model identifiers. Adding a Python wrapper around a second survey pass would retain the cross-language transfer.

Pin [rosetta-ptf 0.1.0](https://github.com/rogerlew/rosetta/tree/v0.1.0/rust) in both languages. This first release has little API history and a shared upstream maintenance dependency. Funding and maintainer succession are unknown. The standard library interface takes slices of numbers. Cargo adds one package to the workspace graph. Rayon and its five transitive packages already resolve there. The CPython 3.12 wheel requires NumPy, already present. The published crate builds with Rust 1.88 or later and ships the models and GPL-2.0-or-later notice. The Linux py312 extension grew from 833,368 to 3,025,136 bytes. Keep its companion license with the package.

## Measured results

We compared WEPPpy 0f916a89a and wepppyo3 190f86a with this worktree and 9a3b669. Blackwood and Cedar supplied 468 horizons in 121 cached map units. Of the 385 eligible horizons, 63 required at least one estimated water content. The two paths selected identical components, masks, restrictions and estimate flags. All 121 V7778 bodies were byte-identical, excluding descriptive headers. Maximum absolute differences before formatting were 3.34 × 10⁻¹⁶ for water fractions and 2.14 × 10⁻¹⁴ µm/s for conductivity (upper bounds rounded up). The old WEPPpy caller also produced the same bodies with the new extension.

The two-OFE Disturbed replay checked 92 Blackwood and 26 Cedar survey profiles, including YAML and V7778 preparation, surface overrides and bottom conductivity. The other three profiles use canned inputs. Separately, applying both H2 and H3 to each eligible texture gave 770 comparisons of all seven wheel outputs against Python Rosetta 1c22335. All passed NumPy allclose with relative and absolute tolerances of 1e-12. The H3 probe uses the profile density for comparison, even where the actual survey correctly chose H2.

| Measurement | Previous | Native |
|---|---:|---:|
| Blackwood build, 94 map units, median seconds | 1.045 | 0.113 |
| Cedar build, 27 map units, median seconds | 0.014 | 0.015 |
| Warm Blackwood derivation, median ms | 35.41 | 31.18 |
| Warm Cedar derivation, median ms | 2.13 | 2.26 |
| Process peak RSS, median KiB | 284,308 | 276,328 |
| Process CPU, median seconds | 19.29 | 18.06 |
| Process block reads, range | 0–3,656 | 0 |
| Process block writes | 4,040 | 4,040 |

Three fresh Linux CPython 3.12 processes per path ran in alternating order on the same host. Each process built Blackwood then Cedar, with four repeated derivations after each build. Timing covers the cached collection build. CPU, memory and block counters from getrusage cover the whole process including imports, repeated calls and result files. The OS page cache was shared. Cedar and warm runs show little benefit. These timings cannot predict total project or simulation speed.

## Reproduction

Use the same two immutable project snapshots as the [previous survey check](../20261226_forest_rs_soils/tracker.md#december-28-survey-bottom-check). Run the following from each checkout root with its matching py312 package on PYTHONPATH. Use a new OUT directory per process and point BLACKWOOD and CEDAR at those projects. The earlier helper copies each cache and WAL into scratch. Only the preceding Python path requires the old Rosetta reference.

~~~sh
mkdir "$OUT"
export OUT BLACKWOOD CEDAR
PYTHONPATH=".:docs/work-packages/20261226_forest_rs_soils/artifacts:$PYTHONPATH" python -B - <<'PY'
import json, os, resource, tempfile, time
from pathlib import Path
from replay import survey_check, survey

out = Path(os.environ["OUT"])
for name in ("blackwood", "cedar"):
    with tempfile.TemporaryDirectory() as tmp:
        soils = survey_check(Path(os.environ[name.upper()]) / "soils", Path(tmp), False)
        view = next(iter(soils.values())).ssurgo_c
        keys = sorted(soils)
        for _ in range(4):
            start = time.perf_counter()
            batch = survey._derive(view, keys)
            print(name, time.perf_counter() - start)
        (out / (name + ".json")).write_text(json.dumps(batch, sort_keys=True))
        (out / (name + ".sol")).write_text("\n".join(
            s.build_file_contents().split("Any comments:")[-1] for s in soils.values()))
print(resource.getrusage(resource.RUSAGE_SELF))
PY
sha256sum "$OUT"/*.sol
~~~

Compare keyed JSON rows field by field and use cmp on each pair of concatenated bodies. Expected SHA-256 digests follow.

- Blackwood `b6bc399d7d44047bf048bc67729d2e763a39fcd727b0fac4f803e80aee8ec475`
- Cedar `665106f0e35e5c14c4abb856c9e7269cc4dceaa98a67fd70678b86e63350c322`

Run the export check in the candidate checkout with a local Forest-RS soil exporter. The replay here used Forest-RS 1.3.3 (executable SHA-256 01de514210292bd0d59472ee76f80845288ce5a17b335cbd866c718c6ba8e449).

~~~sh
PYTHONPATH=".:${PYTHONPATH}" python -B docs/work-packages/20261226_forest_rs_soils/artifacts/check_bottom.py \
    "$TEST_FOREST_SOIL_EXPORTER" "$BLACKWOOD" "$CEDAR"
~~~

This work preserves the existing geological classification, rock policy, retention source selection, restrictive-layer conversion and generated format. The replay establishes computational agreement. It cannot validate bedrock eligibility or measured water capacity. No watershed rerun or deployment is part of the integration.
