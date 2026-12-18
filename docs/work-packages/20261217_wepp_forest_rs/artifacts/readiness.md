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
| Isolated source build of main | Both reporting APIs decoded 365 rows. Day 1 runoff volume 3398.627685547 m³ and detachment 16324.685988173002 kg agreed with direct output to displayed rounding. Weighted AgFields composition still rejects 2.2 by design, including dry shards. |
| Original Parquet with packaged and rebuilt extensions | `hillslope_watbal_wepp_ids` and WEPPpy `run_totalwatsed3` failed with `Could not parse metadata: bad data`. Packaged `hillslope_watbal_to_parquet` failed directly too. |
| Diagnostic control | PyArrow read and rewrote copies of `H.wat`, `H.pass`, `H.soil` and `H.element`. Both extensions then returned hill ID 1, two water balance rows and 365 TotalWatSed3 rows. This isolates a file compatibility issue. It does not establish its precise cause, numerical parity or an acceptable production workaround. |

Forest uses Parquet 60.1.0 and the isolated reader resolved 53.4.1. Inspect writer metadata and reader compatibility before deciding which side to change. Preserve direct consumer tests even after a new HBP reader ships. Daily reporting and weighted routing have distinct requirements.

## Repeat the local probes

Use a clean scratch directory, the archive above and repositories containing the named commits. Set `ARCHIVE` to the verified Linux tarball. Run from the WEPPpy root with CPython 3.12 and PyArrow. The source probe used a standalone crate because the full workspace also resolves a sibling Peridot checkout.

```bash
set -euo pipefail
root=$PWD
py=/workdir/wepppy/.venv/bin/python
tmp=$(mktemp -d)
tag=wepp_forest_rs_261218
pin=fd01cc0c642a5c0e2703837d7708961edc458782
src=4a38afac97ee30eb520f355d636bd4a6e5840442
tar -xf "$ARCHIVE" -C "$tmp"
git -C /workdir/wepp-forest-rs archive f6724597f9b819397e547bc5b5dbc696094f56ca \
  examples/run-files examples/delicate-game tests/fixtures/channel-runon | tar -xC "$tmp"
git -C /workdir/wepppyo3 archive "$pin" release/linux/py312/wepppyo3 | tar -xC "$tmp"
cd "$tmp"
bin="$tmp/$tag/$tag"
sha256sum "$bin" "${bin}_hill"
case=examples/run-files
"${bin}_hill" hillslopes "$case/output" "$case/p1.run.toml"
"$bin" watershed "$case/pw0.run.toml" "$case/output"
head -2 "$case/output/sediment_budget.csv"
export WEPPPYO3_INTERCHANGE_RELEASE_ROOT="$tmp/release/linux/py312"
export PYTHONPATH="$WEPPPYO3_INTERCHANGE_RELEASE_ROOT:$root"
"$py" "$root/docker/wepppyo3-interchange-preflight.py"
```

Run the following with `"$py"` in that shell. Each operation prints its own result so the first failure does not hide the second. The baseflow values exercise the report interface only.

```python
from pathlib import Path
from types import SimpleNamespace
import pyarrow.parquet as pq
import wepppyo3.wepp_interchange as native
from wepppy.wepp.interchange.totalwatsed3 import run_totalwatsed3

out = Path("examples/run-files/output")
tables = out / "interchange"
print(native.wepp_interchange_rust.__file__)
print({p.name: pq.read_table(p).num_rows for p in tables.glob("*.parquet")})
opts = SimpleNamespace(gwstorage=200, bfcoeff=0.04, dscoeff=0)
for label, operation in [
    ("pass", lambda: len(native.hillslope_pass_to_columns(
        str(out / "H1.hbp"), 1, 2, pass_family="hbp")["year"])),
    ("water", lambda: native.hillslope_watbal_wepp_ids(str(tables / "H.wat.parquet"))),
    ("total", lambda: pq.read_table(run_totalwatsed3(tables, opts)).num_rows),
]:
    try:
        print(label, operation())
    except (RuntimeError, ValueError) as error:
        print(label, error)
```

For the source comparison, extract `wepp_interchange` from `$src` into an empty directory outside any Cargo workspace. From that crate run `PYO3_PYTHON="$py" cargo build --offline` and `PYO3_PYTHON="$py" cargo test --offline --locked --lib hill_hbp`. The generated lockfile hashed to `d868b159f619c03b2695183b5923f673ed36a8df5ca7f1b90a1d4a2fac2458d8`. The filtered Rust tests passed 23 cases. Stage the debug library as `wepppyo3/wepp_interchange/wepp_interchange_rust.so` with both package initializers from `$src` in a separate scratch import root. Prepend that root to `PYTHONPATH` and repeat the Python probe in a fresh process. From the source tree, `"$py" -B -m pytest -q tests/wepp_interchange/test_native_parquet_writers.py` passed 7 cases. This debug build was never installed or approved for release.
