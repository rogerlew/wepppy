# WEPP Interchange

**Conformance pending.** The [Forest native contract](../../../docs/schemas/forest-native-contract.md#shared-reads-and-recovery) takes precedence for its scope. For both engines, discovery and report reads must preserve interchange even when run_interchange=True. Manifest mismatch never authorizes deletion.


WEPP interchange converts WEPP hillslope and watershed text reports into
versioned, unit-aware Parquet datasets for queries, derived products, and
exports. WEPPpy provides the public orchestration API;
`wepppyo3.wepp_interchange` is the required report parser and primary Parquet
writer.

## Runtime Contract

There is one production conversion path:

```text
WEPP text reports
    -> WEPPpy public facade and orchestration
    -> required WEPPpyo3 parser/writer
    -> atomic Parquet publication
    -> DuckDB queries, derived products, and exports
```

WEPPpy does not recover from a missing or failing native writer by parsing the
report in Python. The public exception hierarchy is:

- `WeppInterchangeNativeError`: base native-boundary failure;
- `WeppInterchangeUnavailableError`: missing module or required symbol;
- `WeppInterchangeExecutionError`: native parse, I/O, schema, or writer failure.

Each error identifies the operation, retains the original failure as its cause,
and stops before replacing the affected final target. See the
[native contract](wepppyo3-interchange-spec.md) and
[ADR-0020](../../../docs/adrs/ADR-0020-require-wepppyo3-interchange.md).

`run_totalwatsed3()` also requires the native producer. WEPPpy resolves paths,
baseflow scalars, subset IDs, and ash controller metadata; Rust performs the
PASS/WAT/soil/element/ash aggregation and atomic publication. There is no Python
or DuckDB producer fallback. The paired release must export
`totalwatsed3_to_parquet`; service startup verifies both the API and shared-object
hash. Interchange README generation reads only the schema and three preview rows
from each Parquet file, so documentation does not reload a complete run table.
## Outputs

Hillslope writers combine sorted per-hillslope sources into one table. A large watershed can have several hillslopes in one physical row group. Select hillslopes by their identity column.

| Input pattern | Output |
| --- | --- |
| `H*.pass.dat` | `H.pass.parquet` |
| `H*.ebe.dat` | `H.ebe.parquet` |
| `H*.element.dat` | `H.element.parquet` |
| `H*.loss.dat` | `H.loss.parquet` |
| `H*.soil.dat` | `H.soil.parquet` |
| `H*.wat.dat` | `H.wat.parquet` |
| `../runs/p<ID>.wq.dailyChemicals.txt` (selected hillslopes) | [`H.wq.daily.parquet`](../../../docs/schemas/wepp-wq-daily-chemistry.md) |

Watershed writers produce:

| Input | Output |
| --- | --- |
| `pass_pw0.txt` | `pass_pw0.events.parquet`, `pass_pw0.metadata.parquet` |
| `ebe_pw0.txt` | `ebe_pw0.parquet` |
| `chan.out` | `chan.out.parquet` |
| `chanwb.out` | `chanwb.parquet` |
| `chnwb.txt` | `chnwb.parquet` |
| `soil_pw0.txt` or `.gz` | `soil_pw0.parquet` |
| `loss_pw0.txt` | average and all-years hill, channel, outlet, and class-data Parquet tables |
| `tc_out.txt` | `tc_out.parquet` |

The aggregate entry points preflight all required native symbols for the selected
formats before starting conversion. Watershed
formats run concurrently after that preflight; hillslope formats run as
source-ordered native bulk conversions.

## Quick Start

```python
from pathlib import Path

from wepppy.wepp.interchange import (
    run_wepp_hillslope_interchange,
    run_wepp_watershed_interchange,
)

output = Path("/wc1/runs/example/wepp/output")
run_wepp_hillslope_interchange(output, start_year=2000)
run_wepp_watershed_interchange(output, start_year=2000)
```

Both aggregate functions return `output/interchange`. Individual public writers
return the path or paths established by their existing facade contract.

`delete_after_interchange=True` removes covered text sources only after the
selected aggregate completes and writes its version manifest. Source removal is
audited in `wepp/output/interchange.log`.

## Version and Schema Metadata

Every primary table carries the dataset version metadata defined by
`schema_with_version()`, including `dataset_version_major` and
`dataset_version_minor`. `interchange_version.json` records the directory-level
version.

A major version mismatch must stop conversion and preserve existing results. A minor version is additive and compatible.
Downstream consumers can use `needs_major_refresh()` before opening an older run.

Fields carry `units` and `description` metadata. Unit metadata documents values;
query engines do not apply conversions automatically.

Calendar-aware formats use a discovered `climate/wepp_cli.parquet` when present.
If no climate resource exists, native writers use their established Gregorian
behavior. An existing unreadable climate Parquet fails explicitly.
The missing-Parquet producer records verified CLI lineage and atomically publishes
rows without changing hint/first-CLI selection. Existing-file calendar reads do
not certify legacy lineage for post-fire execution. See the
[CLI lineage contract](../../../docs/schemas/climate-parquet-lineage-contract.md);
retained export history is under `climate_artifacts/cli_parquet/attempts/`.

## Public APIs

The main orchestration and consumer APIs are:

| Function | Purpose |
| --- | --- |
| `run_wepp_hillslope_interchange()` | Generate all selected hillslope tables and the version manifest. |
| `run_wepp_watershed_interchange()` | Generate the selected watershed tables and the version manifest. |
| `run_wepp_*_interchange()` | Generate one report family's primary Parquet output. |
| `run_totalwatsed3()` | Build daily watershed hydrology, sediment, baseflow, and optional ash summaries with the required native producer. |
| `generate_interchange_documentation()` | Render schemas and sample rows beside a generated interchange directory. |
| `totalwatsed_partitioned_dss_export()` | Write per-channel DSS time series. |
| `chanout_dss_export()` | Write channel peak DSS records from `chan.out.parquet`. |

`max_workers` remains accepted by hillslope facades for caller compatibility,
but parsing and primary Parquet construction occur inside the native bulk writer.

## Derived Products

`run_totalwatsed3()` delegates hillslope PASS and WAT aggregation to Rust. It can add
baseflow diagnostics and first-year ash transport mass from ash-run Parquet.
See [README.totalwatsed3.md](README.totalwatsed3.md) for formulas and units.

DSS export reads interchange and derived Parquet; it is not part of the native
report parser boundary. See [README.dss_export.md](README.dss_export.md) for the
DSS and browse workflow.

The query engine discovers interchange tables through the required native
`catalog_scan` operation, then uses DuckDB for table access. Incremental
catalog bookkeeping remains Python orchestration, but a full scan does not have
a Python implementation.

## Adding or Changing a Format

A new primary format requires paired changes:

1. Add or change the parser, schema metadata, atomic writer, and release export
   in `/home/workdir/wepppyo3/wepp_interchange`.
2. Build and test the release package under
   `/home/workdir/wepppyo3/release/linux/py312`.
3. Add or update the stable WEPPpy facade, schema declaration, stub, and aggregate
   preflight symbol inventory.
4. Add fixture coverage for values, metadata, row ordering, native failure, and
   target non-publication.
5. Update the native contract and bump `INTERCHANGE_VERSION` when compatibility
   rules require it.
6. Recreate every local Python service that imports WEPPpyo3 and verify the
   loaded extension path and SHA-256.

Do not add a Python report parser, record-batch builder, or alternate primary
Parquet writer as a recovery path. Rollback restores a known-good paired release.

## Validation

Run focused WEPPpy validation with:

```bash
wctl run-pytest tests/wepp/interchange
wctl run-stubtest wepppy.wepp.interchange
wctl check-test-stubs
```

Run the native crate and release-package validation from `/home/workdir/wepppyo3`:

```bash
cargo test -p wepp_interchange_rust
PYTHONPATH=release/linux/py312 \
  /home/workdir/wepppy/.venv/bin/pytest -q tests/wepp_interchange
```

The release tests must import the release tree being deployed, not an unrelated
installed copy.

## Troubleshooting

### Native module unavailable

Confirm the paired release exports the full API and that the runtime imports its
shared object from the expected release tree. In the local forest stack,
`docker/wepppyo3-interchange-preflight.py` logs the resolved path and SHA-256 for
the web, query, RQ, worker, and scheduler processes and rejects a baked
development copy when the bind-mounted release is authoritative.

### Native conversion failed

Read the `WeppInterchangeExecutionError` message and chained cause. Native errors
include operation context; parser errors should include the source and record
location when available. Fix the input or paired release, then rerun the facade.

### Version mismatch

Restore a compatible dataset or explicitly migrate verified Fortran sources. Preserve prior results until validation succeeds.

### Empty tables

Check that WEPP completed and wrote the expected source names. A valid empty
Parquet may represent a present source with no report records; a missing source
may be either an allowed empty family or an explicit input error depending on the
format.

## Related Documentation

- [Native interchange contract](wepppyo3-interchange-spec.md)
- [Fixture and test guide](../../../tests/wepp/interchange/README.md)
- [WEPPpyo3-only cutover package](../../../docs/work-packages/20260715_wepppyo3_only_interchange/package.md)
- [Query engine](../../query_engine/README.md)
- [WEPPpy architecture](../../../ARCHITECTURE.md)

### Physical daily water for consumers

`load_hill_wat_dataframe(..., collapse="daily")` weights local measurements by
represented OFE area, selects physical terminal WAT Q, and divides terminal
lateral volume by the complete native hillslope area. Missing known terminals,
duplicate daily OFEs and invalid geometry fail explicitly. Raw interchange and
`collapse=None` retain their schemas. Corrected frames carry `mofe-water-v2` and
source identity metadata plus a pre-read SHA256 for downstream Ash provenance.
An explicit Ash batch cache shares the digest across hills; fresh batches and
standalone loads always recompute it. A later
source hash must never be attached to an older loaded dataframe. QOFE is a version-sensitive
diagnostic, never an inferred replacement for physical runoff. See the
[water aggregation contract](../../../docs/schemas/hillslope-water-aggregation-contract.md).

## User interpretation and metadata maintenance

Start with [Understanding water balance and runoff](../../weppcloud/routes/usersum/weppcloud/water-balance-and-runoff.md)
and [Water and PASS variables](../../weppcloud/routes/usersum/weppcloud/water-pass-variables.md).
The run-specific README is a bounded schema/sample reference, not a provenance
certificate. Python facade descriptions and native Arrow descriptions must agree.
Description updates do not change machine unit labels, convert old files, or
certify old report caches. Inherited PASS sediment-fraction unit labels are known
incorrect; the reference documents physical fractions while compatibility work
on project-unit exports remains separate.

### Explicit migration recovery

Run explicit migration on a disposable copy with complete Fortran text or HBP sources. Allow scratch capacity for another copy of the regular output files and local WQ inputs. Conversion stages the tables and publishes into an absent or empty interchange directory only. Even --force preserves an occupied target. Recover an existing partial directory on a copy and compare the new inventory before any operator-authorized replacement. Activation and reports never request regeneration.
