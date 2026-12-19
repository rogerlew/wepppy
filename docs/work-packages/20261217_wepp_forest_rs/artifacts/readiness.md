# Forest 1.2.0 and wepppyo3 readiness

Local observations on Linux x86-64, 2026-12-18 00:43–00:47 UTC. **Hold integration.** The connected model example works. The packaged native reporting path fails on both the pass and the direct Parquet output. These probes used scratch directories outside the checkouts. They establish no NoDb, RQ, browser, scientific parity or deployment result.

## Identities

Remote refs observed with `git ls-remote` at 00:43 UTC and compared with local objects.

| Component | Revision or digest |
| --- | --- |
| WEPPpy master and test base | `86e3f20a8301917847218d69521e26218de1c626` |
| Forest main | `6abb51b8be64890f926a40ea4f39a27cc4310973` |
| [Forest 1.2.0 Linux release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261218) | `wepp_forest_rs_261218` at `f6724597f9b819397e547bc5b5dbc696094f56ca`, ancestor of main, sidecar source branch `build/1.2.0` |
| Cached public Linux archive SHA-256 | `fb76297f4f218fa0325c0a4e1454e828d19c95257d05313b4ec2da40f917fb9d` |
| Both role executables, matching sidecars and release notes | `3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c` |
| WEPPpy production and test Dockerfile pin | `fd01cc0c642a5c0e2703837d7708961edc458782` |
| [wepppyo3 main](https://github.com/wepp-in-the-woods/wepppyo3/commit/4a38afac97ee30eb520f355d636bd4a6e5840442) | `4a38afac97ee30eb520f355d636bd4a6e5840442` |
| Packaged Linux CPython 3.12 interchange extension in both revisions | `0803db0fbea346792760eff535a1912010027d3f17c4739f41598874c49133ba` |

The working trees differ. `/workdir/wepp-forest-rs` was on `build/1.0.0` at `8f6832b`. `/workdir/wepppyo3` was on `5e3540f` with local edits. Its installed extension hashed to `7f67d3a8e56066d43b2fdb1ffc5360d357d61f2fcc963190c67fe288373702ad`. The local virtualenv failed `docker/wepppyo3-interchange-preflight.py` for missing `ag_fields_hbp_header`, `hbp_physical_day_calendar`, `hillslope_chemistry_to_parquet` and `palouse_surface_conductivity`. The isolated Dockerfile pin passed preflight. Check actual import paths because development mounts the sibling tree.

## Results

| Probe | Result |
| --- | --- |
| WEPPpy paired capability and soil readers | MOFE true, Single User-Defined false. The sidecars omit `soil_input_capacity`, so WEPPpy returns 10. Actual Rust capacity remains unqualified. |
| [Connected storm](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/f6724597f9b819397e547bc5b5dbc696094f56ca/examples/run-files) | Both role commands exited 0. Generated `H1.hbp`, 20 Parquet tables readable with PyArrow 16.1.0, interchange 1.2 manifest and three CSVs. Day 1 outlet sediment was 6263.243014742341 kg in `sediment_budget.csv`. |
| HBP header and direct tables | `WFPHBP01`, major 2, minor 2, producer `wepp-forest-rs/interval-v1`. Pass SHA-256 `a3c85b25658c6a240e0d20c6d6b5209700de2760df97b32e8e0ca40154c6ab17`. `H.pass`, `H.wat` and `H.peak` each have 365 rows. Day 1 five-minute peak was 1.8048204051730015 m³/s. |
| Packaged pass APIs | `hillslope_pass_to_columns` and `ag_fields_hbp_header` raised `unsupported schema minor`. |
| Isolated source build of main | `hillslope_pass_to_columns` and `hillslope_pass_files_to_parquet` each yielded 365 daily records. Day 1 runoff volume 3398.627685547 m³ and detachment 16324.685988173002 kg agreed with direct output to displayed rounding. Weighted AgFields composition still rejects 2.2 by design, including dry shards. |
| Original Parquet with packaged and rebuilt extensions | `hillslope_watbal_wepp_ids` and WEPPpy `run_totalwatsed3` failed with `Could not parse metadata: bad data`. Packaged `hillslope_watbal_to_parquet` failed directly too. |
| Diagnostic control | PyArrow read and rewrote copies of `H.wat`, `H.pass`, `H.soil` and `H.element`. Both extensions then returned hill ID 1, two water balance rows and 365 TotalWatSed3 rows. This isolates a file compatibility issue. It does not establish its precise cause, numerical parity or an acceptable production workaround. |

Forest uses Parquet 60.1.0 and the isolated reader resolved 53.4.1. Inspect writer metadata and reader compatibility before deciding which side to change. Preserve direct consumer tests even after a new HBP reader ships. Daily reporting and weighted routing have distinct requirements.

## Additional checks during independent review

On 2026-12-18 01:11–01:13 UTC the release archive and both role hashes matched again. The existing `tools/check_wepp_binary_provenance.sh` exited 1 for the pair. Calling `wepp_runner.wepp_runner._assert_binary_runtime_provenance` separately on each raised `ldd did not resolve libgfortran`. Both roles are dynamically linked without that library. Direct CLI success does not qualify WEPPpy launch. Preserve the Fortran guard and require a reviewed Rust rule at both checks.

Both the pin and isolated source build produced **0 of 20** Parquet schemas with fields through `wepppy.query_engine.activate._build_catalog` and **20 of 20** via `_build_catalog_subset`. The full scan listed all 20 paths. The native `wepp_interchange/src/catalog.rs` discards reader initialization errors, while the subset uses PyArrow. Test actual field content even when a refresh succeeds.

The native reviewer also changed the example routing step to 300 seconds on a disposable copy. The watershed command exited 1 with `expected parabolic MC4 channels at 600 seconds with peak or timestep output`. The unchanged example uses 600 seconds. See the [dispositions](review-disposition.md) for the linked implementation gates.

## Embedded schema probe

On 2026-12-18 at 05:15 UTC the fresh 1.2.0 connected example produced 20 Parquet files. PyArrow read `schema_version` on all 20 and 315 field occurrences with names and types. Of these, 173 had nonempty descriptions and 189 had nonempty units. The counts include repeated fields across tables. Some fields have no physical unit. For a field with both annotations, `H.wat.parquet` field `Q` has type `double`, units `mm` and a description explaining the physical terminal runoff depth.

The pinned `catalog_scan` listed all 20 files and returned zero populated field lists. Forest already embeds schemas. The probe distinguishes missing annotations from reader failure and leaves the underlying reader error unresolved.

## Repeat the local probes

This is a diagnostic reproduction of known failures. It exits nonzero on reader errors or missing schemas. Use Bash from the WEPPpy worktree, Linux CPython 3.12 and PyArrow. Set `ARCHIVE` to the absolute path of the Linux archive. Use the exact Git objects above. The unmodified fixture is synthetic year 1. Run the blocks in the same shell and keep scratch output outside any checkout.

```bash
set -euo pipefail
root=$PWD
py=/workdir/wepppy/.venv/bin/python
tmp=$(mktemp -d)
tag=wepp_forest_rs_261218
pin=fd01cc0c642a5c0e2703837d7708961edc458782
src=4a38afac97ee30eb520f355d636bd4a6e5840442
verify_file() { printf '%s  %s\n' "$1" "$2" | sha256sum --check --strict -; }
verify_file fb76297f4f218fa0325c0a4e1454e828d19c95257d05313b4ec2da40f917fb9d "$ARCHIVE"
tar -xf "$ARCHIVE" -C "$tmp"
git -C /workdir/wepp-forest-rs archive f6724597f9b819397e547bc5b5dbc696094f56ca \
  examples/run-files examples/delicate-game tests/fixtures/channel-runon | tar -xC "$tmp"
git -C /workdir/wepppyo3 archive "$pin" release/linux/py312/wepppyo3 | tar -xC "$tmp"
cd "$tmp"
bin="$tmp/$tag/$tag"
for role in "$bin" "${bin}_hill"; do
  verify_file 3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c "$role"
done
export WEPPPYO3_INTERCHANGE_RELEASE_ROOT="$tmp/release/linux/py312"
export PYTHONPATH="$WEPPPYO3_INTERCHANGE_RELEASE_ROOT:$root"
verify_file 0803db0fbea346792760eff535a1912010027d3f17c4739f41598874c49133ba \
  "$WEPPPYO3_INTERCHANGE_RELEASE_ROOT/wepppyo3/wepp_interchange/wepp_interchange_rust.so"
"$py" "$root/docker/wepppyo3-interchange-preflight.py"
case=examples/run-files
(
  unset WEPP_WQ_{CONFIG,BUDGET_FILE,CARBON_FILE,SURFACE_FILE,LAYER_FILE}
  "${bin}_hill" hillslopes "$case/output" "$case/p1.run.toml"
  "$bin" watershed "$case/pw0.run.toml" "$case/output"
)
verify_file a3c85b25658c6a240e0d20c6d6b5209700de2760df97b32e8e0ca40154c6ab17 "$case/output/H1.hbp"
head -2 "$case/output/sediment_budget.csv"
```

Save this Python block as `$tmp/check.py`. Each invocation copies the original generation to a new directory because TotalWatSed3 writes to its input directory. The baseflow values and hill 1 to TOPAZ 11 mapping exercise the report interfaces only.

```python
from pathlib import Path
import shutil, sys, tempfile
from types import SimpleNamespace
import pyarrow.parquet as pq
import wepppyo3.wepp_interchange as native
from wepppy.query_engine.activate import _build_catalog, _build_catalog_subset
from wepppy.wepp.interchange.totalwatsed3 import run_totalwatsed3

extension = Path(native.wepp_interchange_rust.__file__).resolve()
print(extension)
if not extension.is_relative_to(Path(sys.argv[1]).resolve()):
    raise SystemExit("wrong extension")
project = Path(tempfile.mkdtemp(dir=Path.cwd()))
out = project / "wepp/output"
shutil.copytree("examples/run-files/output", out)
tables = out / "interchange"
wat = str(tables / "H.wat.parquet")
counts = {p.name: pq.read_table(p).num_rows for p in tables.glob("*.parquet")}
print(counts)
embedded = [pq.read_schema(tables / name) for name in counts]
print("versioned tables", sum(bool((s.metadata or {}).get(b"schema_version")) for s in embedded))
print("fields", sum(map(len, embedded)))
for key in (b"description", b"units"):
    print(key, sum(bool((f.metadata or {}).get(key)) for s in embedded for f in s))
peak = pq.read_table(tables / "H.peak.parquet")
print("null starts", peak["peak_5min_start_s"].null_count)
failed = len(counts) != 20 or peak.num_rows != 365
schemas = []
for rows in (_build_catalog(project), _build_catalog_subset(project, tables)):
    fields = {r["path"]: (r.get("schema") or {}).get("fields")
              for r in rows if r["path"].endswith(".parquet")}
    print("schemas", sum(bool(f) for f in fields.values()), "of", len(fields))
    schemas.append(fields)
failed |= len(schemas[0]) != 20 or not all(schemas[0].values()) or schemas[0] != schemas[1]
opts = SimpleNamespace(gwstorage=200, bfcoeff=0.04, dscoeff=0)

def water():
    dest = project / "water.parquet"
    native.hillslope_watbal_to_parquet(wat, str(dest), {1: 11})
    t = pq.read_table(dest)
    return (t.num_rows, set(t["TopazID"].to_pylist()),
            (t.schema.metadata or {}).get(b"hillslope_watbal_aggregation"))

for label, operation, expected in [
    ("pass", lambda: len(native.hillslope_pass_to_columns(
        str(out / "H1.hbp"), 1, 2, pass_family="hbp")["year"]), 365),
    ("IDs", lambda: native.hillslope_watbal_wepp_ids(wat), [1]),
    ("water", water, (2, {11}, b"mofe-water-v2")),
    ("total", lambda: pq.read_table(run_totalwatsed3(tables, opts)).num_rows, 365),
]:
    try:
        result = operation()
        print(label, result)
        failed |= result != expected
    except (RuntimeError, ValueError) as error:
        print(label, error)
        failed = True
sys.exit(int(failed))
```

Run the pinned probe separately with `"$py" check.py "$WEPPPYO3_INTERCHANGE_RELEASE_ROOT" || echo "pin exit $?"` so the known exit 1 is visible and the shell stays open for diagnosis. For qualification run each check directly and require exit 0. Keep the same shell variables for the rebuild. Use a clean import root and an isolated Git fetch because the local sibling may lack the source object. The standalone build avoids unrelated workspace requirements for Peridot. Offline Cargo needs cached dependencies. A different lock digest means a different dependency resolution and needs a separate record.

```bash
git init -q --bare "$tmp/reader.git"
git -C "$tmp/reader.git" fetch --depth=1 https://github.com/wepp-in-the-woods/wepppyo3.git "$src"
git -C "$tmp/reader.git" archive "$src" wepp_interchange \
  tests/wepp_interchange/test_native_parquet_writers.py | tar -xC "$tmp"
mkdir "$tmp/probe"
git -C "$tmp/reader.git" archive "$src" release/linux/py312/wepppyo3/__init__.py \
  release/linux/py312/wepppyo3/wepp_interchange/__init__.py | tar -xC "$tmp/probe" --strip-components=3
(
  cd wepp_interchange
  export PYO3_PYTHON="$py" CARGO_TARGET_DIR="$PWD/target"
  cargo build --offline
  verify_file d868b159f619c03b2695183b5923f673ed36a8df5ca7f1b90a1d4a2fac2458d8 Cargo.lock
  cargo test --offline --locked --lib hill_hbp
  cp target/debug/libwepp_interchange_rust.so "$tmp/probe/wepppyo3/wepp_interchange/wepp_interchange_rust.so"
)
(
  export PYTHONPATH="$tmp/probe:$root"
  "$py" -B -m pytest -q tests/wepp_interchange/test_native_parquet_writers.py
  "$py" check.py "$tmp/probe"
)
```

Expect 23 selected Rust tests and seven Python tests to pass, followed by 365 pass rows and exit 1 from the catalog and report failures. The debug library has no release approval. A green probe alone would still leave the [semantic and environment checks](../prompts/completed/implementation.md#validation-and-acceptance) open.

## R7 runner experiment

On 2026-12-18 at 01:38 UTC, tested the verified Linux 1.2.0 hillslope role in a disposable directory. Forest `f672459`, `src/continuous/parquet.rs`, reads the controls, sorts them by ID, simulates each hill in a sequential loop and publishes one combined dataset after all succeed. The watershed thread option does not parallelize that loop. WEPPpy currently schedules hills separately in `wepppy/nodb/core/wepp_run_service.py`.

Reproduce with the release and inputs above. Duplicate `examples/run-files/p1.run.toml` beside the original as `p2.run.toml` and change only `hillslope_id` to 2 and `outputs.pass` to `H2.hbp`. These are two IDs using identical one-year forcing and physical inputs. Use a fresh destination for each test except the deliberate collision.

| Experiment | Observed result |
| --- | --- |
| One `hillslopes` invocation with p2 then p1 | Exit 0, both passes and seven tables in numeric ID order. Peak resident memory 11,464 KiB. |
| One invocation with p1 followed by p2 referencing an absent climate file | Exit 1 identifying hillslope 2. Output directory empty, including no hill 1 pass. |
| Two successive single-hill invocations into the same directory | Second exited 1 on an existing `H.loss.parquet`. Only the first pass remained. |
| Two concurrent single-hill invocations into separate directories | Both exited 0. Peak resident memory 11,084 and 11,080 KiB per process. Each HBP SHA-256 matched its counterpart in the combined run. |

For each of the seven names, read both isolated tables with PyArrow and compare `pa.concat_tables([hill1, hill2]).equals(joint, check_metadata=True)`. All returned true. The pass, peak, soil and water tables each contained 730 rows, element 48, loss 10 and event 2. This checks logical table equality with schema metadata. It does not test a production merge writer, diverse inputs, WQ, a routed two-hill network or a representative performance envelope. The original native reader and catalog failures remain open.

A host-only argument length check on 2026-12-18 at 01:40 UTC passed `hillslopes`, `../output` and `p1.run.toml` through `p50000.run.toml` as separate arguments to `/usr/bin/true` in an empty temporary directory. The argument strings used 788,915 bytes including terminators, excluding the executable, pointers and environment. Host `ARG_MAX` was 2,097,152. This tests process launch only. Repeat under the actual worker environment with the selected Forest release before claiming capacity.

At 01:40 UTC the connected single-hill fixture also passed with the proposed project layout. Copy the contents of `examples/run-files`, the referenced `p1.man`, `p1.sol`, `p1.slp`, `pmetpara.txt`, `channel.man` and `channel.sol` into a fresh `wepp/runs`. Use local basenames for those references and `../output/H1.hbp` for the watershed pass. From that directory run the verified hill role with `hillslopes ../output p1.run.toml`, then the watershed role with `watershed pw0.run.toml ../output`. The HBP digest matched the original, 20 tables were present under `wepp/output/interchange`, the pass table contained 365 rows and day-one outlet export remained 6263.243014742341 kg. This exercise used manually staged example files. NoDb and RQ qualification remains open.

## WaTAR water input probe

On 2026-12-18 at 04:23 UTC the verified 1.2.0 hillslope role ran the original `examples/run-files/p1.run.toml` into a fresh `wepp/output`. Using an empty shared cache, `load_hill_wat_dataframe(output, 1, collapse="daily", _source_fingerprint_cache=cache)` returned 365 rows and 32 columns with Julian days 1 through 365. The first row had `Q` 36.66646576 mm and `Area` 92,690.36 m². `water_provenance.bind_model_source(frame, cache)` accepted the fingerprint. This DuckDB-based read is distinct from the failing native hillslope summary reader. NoDb import logged local Redis connection failures. The probe did not run the ash model, AshPost, RQ or the post-ash TotalWatSed3 refresh.

## Run file chemistry and batch failures

On 2026-12-18 at 04:30 UTC, using the verified Linux release above, fresh output directories and all five `WEPP_WQ_*` variables unset, both `run p1.run.toml --parquet OUTPUT 1` and `hillslopes OUTPUT p1.run.toml` succeeded on the original example. Adding only `wq = "p1.wq"` under `[inputs]` made both exit 1 with `unknown field` for `wq` before file lookup. At `f672459`, `src/runfile.rs` defines a strict `HillInputs` and `src/continuous/wq/mod.rs` reads `WEPP_WQ_CONFIG`. The CLI rejects WQ environment settings for `hillslopes`.

For a separate test, copy the original example for IDs 1 through 4, matching `hillslope_id` and `outputs.pass` to each ID. Change `inputs.climate` to `missing1.cli` and `missing3.cli` on hills 1 and 3 respectively. With all four controls in order, `hillslopes` exited 1 reporting only hill 1. Hill 3 alone exited 1 citing its own missing climate. Hills 2 and 4 together exited 0 and produced both passes. In `src/continuous/parquet.rs` both control collection and simulation propagate the first error. Test both stages when qualifying the revised release.

## Water quality selection and copied decks

At `beb6947e3`, `WeppWq.for_run` checks the project module list. In `wepppy/nodb/core/wepp_run_service.py` management preparation or `WeppWq.materialize` supplies an explicit per-hill path. The service checks for existing `p*.wq` files to track the selection receipt. In `wepp_runner/wepp_runner.py`, `_hillslope_environment` clears inherited selection and sets `WEPP_WQ_CONFIG` only for a requested manifest. The vendored Fortran WQ beta 6 source at `3ac8e81f` returns from `wq_configure` when the variable is absent.

Discovery exists downstream. In `wepppy/wepp/interchange/`, `hill_interchange.py` checks for matching files to require the chemistry writer. In `hill_chemistry.py`, `finalize_chemistry` normally uses `wq-selected-hillslopes.txt` but scans local `p<ID>.wq` files without a regular, non-symlink receipt. Its `_source` reads positional `.run` records. The agriculture fertilizer report also constructs conventional filenames. These paths can misidentify inputs in copied decks. Keep them out of Rust selection.

To repeat the 2026-12-18 04:34 UTC probe, copy the original verified Forest 1.2.0 example tree with relative paths intact and add an unreferenced `p1.wq` containing `invalid chemistry` beside the copied control. With `WEPP_WQ_*` unset, run both commands from the [R6 probe](#run-file-chemistry-and-batch-failures) on both trees in separate fresh destinations. Relative filenames and SHA-256 digests matched for all eight `run` files and all nine `hillslopes` files. Setting `WEPP_WQ_CONFIG` to the absolute path of that file made `run` reject the malformed manifest and `hillslopes` reject WQ environment selection. Both exited 1. This verifies current CLI behavior only. The proposed TOML selector still needs a new Forest release.

## Daily hillslope aggregation probe

On 2026-12-18 at 04:40 UTC, a read-only DuckDB check used the retained [dashboard fixtures](../../20261203_wepp_wq_dashboard/artifacts/verify_annual.py) under `/home/workdir/wq-output-evidence`. For each file, group by `wepp_id` and physical `date`. Select surface runoff and sediment at layer 1 and below-profile loss at each OFE’s deepest layer. Add mineral and organic sediment P. For each complete measure, divide the sum of daily flux times OFE area by the sum of those areas. Use length times width divided by 10,000 for hectares. Sum by hillslope and calendar year. Compare modeled area and all six measures against `wepppy/wepp/reports/agriculture_chemistry.py::chemistry_series` on the original file.

| Fixture | Detailed rows | Daily hillslope rows | Hillslope-years | Maximum absolute annual difference (kg/ha) |
| --- | ---: | ---: | ---: | ---: |
| Agriculture 221 | 43,840 | 4,384 | 12 | 1.43e-14 or less |
| Agriculture 222 | 43,840 | 4,384 | 12 | 1.25e-14 or less |
| Three OFEs, year 2000 | 3,294 | 366 | 1 | 4.17e-17 or less |

All 150 annual values agreed within 1.5e-14 kg/ha. The probe measures row reduction and arithmetic on existing outputs. It establishes neither query latency nor native Rust equivalence. At `f672459`, `src/continuous/wq/mod.rs` writes daily OFE and species budgets with optional layer profiles. In `src/continuous/wq/transport.rs`, `bottom` tracks mass leaving the profile and `vertical` tracks internal transfers. Inspect the actual fluxes and routed runon before mapping fields to the dashboard definitions.

## WQ output selection probe

On 2026-12-18 at 04:45 UTC, the proposed [output table](20261217_contract_decision.md#wq-output-selection) was placed immediately after `schema_version = 1` in a synthetic TOML `p1.wq`. WEPPpy’s `wepppy/wepp/wq_manifest.py::parse_wq_manifest` returned the table unchanged. It checks TOML and schema version only. With `WEPP_WQ_CONFIG` pointing to that file, the verified 1.2.0 hillslope role running `run p1.run.toml --parquet OUTPUT 1` exited 1 at line 2 on unknown field `outputs` before reading chemistry inputs. At `f672459` the strict `Manifest` in `src/continuous/wq/input.rs` accepts only `schema_version`, `files`, `denitrification` and `ofe`. This was a parser probe only. Existing optional profiles in `src/continuous/wq/mod.rs` contain layer pools and cannot establish layer flux support.

## Vendored WQ inventory

At `e3615185d` the `wepp_runner/bin` metadata identified six releases with `features.wq_supported = true`. Each has a watershed and a `_hill` executable with paired JSON metadata. All 12 SHA-256 digests matched. The release names are `wepp_261201_wqbeta`, `wepp_261201_wqbeta2`, `wepp_261202_wqbeta3`, `wepp_261202_wqbeta4`, `wepp_261204_wqbeta5` and `wepp_261210_wqbeta6`.

The `wepp_261207` and `wepp_261210` pairs share executable bytes with betas 5 and 6 respectively. Their metadata disables WQ. Preserve those ordinary releases, their provenance, licenses and source notices. The two `wepppy/nodb/configs/palouse-agriculture*.cfg` presets select beta 6 and `wepppy/nodb/mods/weppwq/palouse.py::prepare_inputs` requires it by name. The dated hydrology aliases cannot replace it for WQ. The selector and Palouse tests, release replay, trial and study tools reference beta names.

On 2026-12-18 at 04:48 UTC, a temporary runner directory combined the verified Rust archive with links to the current runner inventory excluding those 24 WQ beta files. Redirecting `wepp_runner.wepp_runner.wepp_bin_dir` there for one process changed `get_linux_wepp_bin_opts()` from 86 to 81 entries. The only removals were the six beta IDs and the sole addition was `wepp_forest_rs_261218`. The current `hillslope_supports_wq` returned false for Rust 1.2.0 and both dated aliases. The Rust release metadata declares TOML and HBP 2.2 and lacks the WQ flags checked by that Fortran helper. This verifies discovery in isolation. The operator qualified 1.2.0 as the replacement. Actual WEPPpy execution and native output integration remain pending.

## Batch progress probe

On 2026-12-18 at 04:55 UTC the verified 1.2.0 Linux hillslope role ran the [two-hill case](#r7-runner-experiment) into fresh output with `WEPP_WQ_*` unset and both process streams captured. It exited 0 with both HBP files and zero bytes on stdout and stderr. The runner could not observe progress through those streams. At `f672459`, the simulation day loop in `src/continuous/mod.rs` and table writes and finalization in `src/interchange/mod.rs` provide candidate points for reporting completed work. This probe measures no stall threshold.

## RQ dependency check

At WEPPpy `ce37ce513`, static inspection of `wepppy/rq/wepp_rq_pipeline.py` shows that `enqueue_wepp_pipeline` schedules watershed preparation after hillslopes and routing after preparation. In `enqueue_wepp_noprep_pipeline` routing depends directly on hillslopes. Both schedule `_build_totalwatsed3_rq` after hillslope interchange and wait for it at return-period analysis and final completion. The queued `run_watershed_rq` calls the runner directly. The synchronous `WeppRunService.run_watershed` separately calls `wepp._build_totalwatsed3()` in its continuous postprocessing path. Guard both paths against duplicate computation.

The current `wepppy/wepp/interchange/totalwatsed3.py` takes `H.pass.parquet`, `H.wat.parquet`, optional `H.soil.parquet` and `H.element.parquet` and configured `gwstorage`, `bfcoeff` and `dscoeff`. These inputs require no routed result. Forest `f672459` stages its interchange additions and checks the existing manifest before publishing by hard links. Test concurrent publication on the worker filesystem. This inspection establishes queue dependencies only. No job tree was run.

## Channel subset probe

On 2026-12-18 at 05:06 UTC at `afbc17644`, a synthetic `WeppTopTranslator` with Topaz hillslopes `[22,23,31,32,33,41,42,43]` and network `{24:[34,44],34:[],44:[]}` exercised the real `_channel_wepp_ids` in `wepppy/wepp/interchange/watershed_totalwatsed_export.py`. Channels 34 and 44 selected WEPP hills 3–5 and 6–8. Channel 24 selected 1–8 including its two local hills.

A second probe used empty pass and water placeholders in a temporary interchange directory and intercepted `call_wepppyo3_interchange` before any native read or write. `run_totalwatsed3` passed the same `wepp/output/interchange/totalwatsed3.parquet` destination for the full run and both tributary subsets. The test double in `tests/wepp/interchange/test_watershed_totalwatsed_export.py` uses different files per channel. This establishes a destination collision risk. No numerical aggregation, file overwrite or DSS generation was tested.

## Water year summary reference

On 2026-12-18 at 05:09 UTC, the verified 1.2.0 Linux hillslope role ran `examples/run-files/p1.run.toml` with WQ environment variables unset. The original `H.wat.parquet` contained one OFE, area 92,690.36 m² and 365 days. Grouping by calendar year plus one for October through December gave the following sums in mm.

| Water year | Days | P | Dp | Q | latqcc | Ep + Es + Er |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 273 | 361.6000 | 1.0526 | 36.6665 | 55.8871 | 325.8482 |
| 2 | 92 | 59.8000 | 0 | 0 | 0 | 52.1798 |

For comparison only, write a PyArrow copy of the daily table to scratch. Run the pinned `fd01cc0` extension’s `hillslope_watbal_to_parquet` on that copy with mapping `{1: 11}`. The two rows had marker `mofe-water-v2`. All ten unrounded values matched independent `math.fsum` totals from the original daily rows exactly. This establishes a single-OFE reference. Direct reading by the pinned extension remains blocked. Multi-OFE equivalence and the proposed Forest writer have yet to be tested.

## Interchange regeneration history

On 2026-12-18 at 05:20 UTC, source history and a scratch check distinguished three operations.

- **Legacy conversion during activation.** `16dc70626` (2025-10-09) generated Parquet when a run lacked an interchange directory. `517370036` (2025-10-13) added version 1.0, manifest checks and removal before rebuilding. The diff shows the intended version refresh. The commit message gives no further rationale. The only later version changes were 1.1 and 1.2 on 2026-01-02 (`999e8edc5` and `c3b6b450f`). Neither triggered a major refresh.
- **Normal Fortran production.** `wepppy/rq/wepp_rq_stage_post.py` explicitly converts fresh outputs. Both aggregate writers also call `remove_incompatible_interchange` before conversion. Cleanup introduced in `29bfb28c2` (2026-01-28) can remove source files after conversion. Four presets including `disturbed9002_wbt.cfg` enable `delete_after_interchange`. A later rebuild can lack the original inputs.
- **Migration.** `wepppy/rq/interchange_rq.py` and `wepppy/tools/migrations/` already have separate conversion paths for older projects. Forced migrations can move the existing directory before conversion. Include both migration scripts and the RQ path in preservation tests.

Ordinary HTTP catalog activation, async refresh and NoDb finalization pass `run_interchange=False`. MCP forced activation uses the default `True`. WEPPcloudR Deval explicitly passes `True` when preparing the report, though an existing readable catalog can bypass generation. Disabling automatic conversion would leave text-only runs needing explicit migration before those consumers can use the tables. This caller review does not measure how many such runs remain.

To reproduce the removal check, create six disposable interchange directories containing a marker file. Leave `interchange_version.json` absent, write malformed JSON (`{`), or write a JSON string for version 1.0, 1.1, 1.2 or 2.0. Call `needs_major_refresh` and `remove_incompatible_interchange` from `wepppy/wepp/interchange/versioning.py` on each. Both returned true and the marker disappeared for absent, malformed and 2.0 manifests. All three 1.x markers survived. This tests the helper alone.

## Peak comparison

On 2026-12-18 at 05:28 UTC the verified 1.2.0 archive reran the connected example in scratch. Read the first storm from the original Parquet files with PyArrow. The three quantities share units but describe different processes.

| Field | Example value in m³/s |
| --- | ---: |
| `H.peak.peak_5min_m3_s`, maximum rolling five-minute mean direct runoff | 1.804820405 |
| `H.pass.peakro`, existing hillslope pass peak | 0.931169942 |
| `ebe_pw0.peak_runoff`, routed watershed discharge | 0.985270858 |

The rolling estimate was 70.097402 mm/h with a window starting 1,460 seconds after midnight. The other 364 rows had a zero rate and null start. Forest `docs/user-guide.md` under “Five-minute hillslope peaks” distinguishes unavailable estimates from a valid zero. Check null rates separately and repeat with the post-merge release.

### What the watershed receives

On 2026-12-18 at 05:32 UTC a fresh `H1.hbp` matched the [baseline digest](#results). Decode the event as in Forest `tests/parquet.rs::check_hourly_pass` with `EventLayout::HourlySurfaces`. Compare `peak_runoff_m3_s` to the largest hourly volume divided by 3,600 and each `intervals[i][0]` divided by 600. The stored peak and maximum hourly mean both equal 0.931169942 m³/s. All six first-hour intervals carry that same rate. The next six carry 0.012893304 m³/s each. The rest of the 144 intervals are dry. This example transmits no within-hour variation.

In Forest 1.2.0, `src/continuous/hbp.rs` defines hourly event duration as volume divided by that peak (3,398.628 m³ / 0.931170 m³/s ≈ 3,649.85 s). The default paired sediment path in `src/pass_store.rs` checks the peak against the hourly volumes. In `src/channel.rs` the HBP 2.2 inlet uses interval volumes. Timed departures can vary within an hour. The hourly-only path in `src/continuous/erosion.rs` divides each hour evenly. Event duration can influence channel transmission losses in `src/continuous/channel_water.rs`. The routed peak is the maximum of the solved reach discharge series. Daily HBP 2.0 instead reconstructs storm inflow using volume, duration and peak.

Forest’s rolling five-minute direct runoff estimate excludes soil return and supplies no complete inflow series. Replacing the scalar alone would violate the hourly consistency check and leave the interval timing unchanged. Recheck the post-merge producer and router before freezing R12.

### Timed storm control

On 2026-12-18 at 05:35 UTC two fresh copies of the 1.2.0 connected example tested whether the watershed receives a timing shift. Set day 1 precipitation, duration, time to peak and intensity in `p1.cli` to zero. Append `[[inputs.rain_events]]` to `p1.run.toml` with `start_day = 1`, `duration_s = 4680`, `depth_mm = 80.0` and `start_s` of 0 or 600. Keep the channel climate identical in both copies. Run both roles, decode `H1.hbp` as above and find the day-one maximum of `mean_m3_s` in `sediment_steps.csv`. These two scheduled storms share a shape. The [original CLIGEN storm](#what-the-watershed-receives) has a different shape and serves only as a separate control.

| Quantity | Start at 0 s | Start at 600 s |
| --- | ---: | ---: |
| HBP surface water (m³) | 3,424.537 | 3,424.537 |
| HBP clock-hour peak (m³/s) | 0.533150 | 0.575953 |
| HBP highest ten-minute mean (m³/s) | 0.967315 | 0.967315 |
| End of that HBP interval (s) | 4,200 | 4,800 |
| End of highest ten-minute mean outlet interval (s) | 4,800 | 5,400 |
| Routed `ebe_pw0.peak_runoff` (m³/s) | 0.966824 | 0.967232 |

The shift survived routing. The clock-hour peak changed because the pulse crossed different hour boundaries. The routed outlet volume and sediment yield also differed slightly between runs. This check establishes timing response only. It does not establish the cause of those differences or validate a proposed solver.

In `src/continuous/mod.rs`, the hourly solver selects timed routing for supplied rain clocks or continuing surface water and recession under supported conditions. With a timed history, pass generation uses the accepted outlet departures. Without one, `HourlyChain::arrivals` divides water and sediment classes evenly within each hour. The independent `src/continuous/peakflow.rs` reporting calculation reconstructs excess for ordinary CLIGEN, starts with empty routing storage and returns a rolling maximum. Its result alone cannot represent the complete, continuous outlet flow.

Remote Forest `main` still pointed to `6abb51b`. The local `r3-candidate` and `exchange-time` source changes inspected against that branch concern channel sediment exchange. No pending fix for the hourly-only path was identified. The intended merge remains unconfirmed.
