# WEPP-WQ output interchange

**Status** — Locally qualified, 2026-12-03 UTC. The mixed parent and all eight Agriculture children publish daily chemistry in their own query catalogs. See the [tracker](tracker.md) for the all-cell comparison, fertilizer response, retry checks and release identities.

**Security impact** — High for run-scoped file handling. The [security review](artifacts/20261203_security_review.md) and [correctness review](artifacts/20261203_correctness_review.md) cover selection and publication.

## Deliverable

Produce a typed Parquet dataset from native `wepp/runs/p<ID>.wq.dailyChemicals.txt` files for management-owned and manually configured WEPP-WQ runs. Cover the mixed parent, individual Agriculture scenarios and other continuous WQ projects. An analyst should be able to select a hillslope, physical date, OFE and soil layer and retrieve a value with its native unit. Document how to compare the same hillslope across two scenario directories.

## Scope and acceptance

- Inventory the native writer formats, units, surface-only fields, deeper-layer fields and pesticide-dependent columns using committed fixtures and generated outputs. The deep rows have fewer fields than the surface header. Preserve the difference between an unavailable value and a reported zero.
- Establish the schema, output name, units, chemistry selection source and query catalog contract before implementation. Retain the raw inputs for existing consumers. Inspect the companion `.chemgraph.txt` and optional diagnostic ledger separately. The current Palouse trial produces an empty chemistry graph file.
- Implement parsing in the existing wepppyo3 interchange crate. Wire WEPPpy's normal parent and Omni finalization paths. Handle mixed cropland and pasture, all-disabled projects, explicit single-hillslope WQ and multiple OFEs with unequal layer counts. Preserve existing run and scenario access boundaries.
- Verify output against decoded raw values and native print precision. Reject corrupt or incomplete selected files with the hillslope, file and record in the diagnostic. On rerun, prevent stale rows and partial publication. Check catalog refresh after both success and failure.
- In the six-year mixed Palouse trial, each selected single-OFE, ten-layer hillslope has 21,920 rows over 2,192 physical dates from 2008 through 2013. Confirm unique date/OFE/layer keys, leap days, surface/deep field placement and no rows for the unselected pasture. Demonstrate a dated fertilizer response query across a matched treatment pair. Preserve hillslope units and areas when reporting totals.

The scope covers model output interchange. New watershed chemistry routing and calibration would require their own model evidence. [Palouse specification](../../schemas/palouse-agriculture-mvp.md) · [Tracker](tracker.md) · [Implementation plan](prompts/completed/implementation.md)
