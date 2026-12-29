# Dependency Evaluation Standard

Gate for evaluating proposed external dependencies before adoption. Agents encountering "should we use X?" questions must run through these gates before recommending integration or starting implementation work.

## Applies When

- A stakeholder, user, or agent proposes adding a new external library.
- A proposal suggests replacing an existing owned component with an external one.
- An institutional or marketing source promotes a tool for adoption.

## The Owned Stack (Performance Baseline)

These components exist because measured Python-only alternatives were inadequate:

| Component | Language | What it replaces | Measured advantage |
|-----------|----------|------------------|--------------------|
| weppcloud-wbt | Rust | WhiteboxTools upstream | Custom hydrology algorithms, VRT windowed reads (17.5x faster, 32x less memory) |
| wepppyo3 | Rust+PyO3 | Selected Python hot paths and file-interchange loops | WEPPpy native kernel and interchange substrate; see `/workdir/wepppyo3/docs/module-registry.md` and `/workdir/wepppyo3/docs/claim-discipline.md` |
| oxidized-rasterstats | Rust | python-rasterstats | 8-17x faster zonal/point stats, 127 tests, 11 regression denylists |
| peridot | Rust | Python watershed abstraction | Explicit graph watershed abstraction; benchmark claims must follow the canonical Peridot benchmark discipline |

Any proposal to replace or supplement these must benchmark against them, not against the Python libraries they already replaced.

## Evaluation Gates (Sequential)

### Gate 1: Precedent Check
Search the precedent registry (below) for prior evaluations of the same or similar dependency. If a completed evaluation exists, reference its outcome before starting new work.

### Gate 2: Capability Overlap Audit
Map the proposed dependency's capabilities against what the current stack already provides. Use `ARCHITECTURE.md` and the owned-stack table above. If the majority of proposed capabilities are already covered, the burden of proof is on the proposal.

### Gate 3: Dependency Tax Assessment
Quantify: transitive dependency count and known CVE exposure, API stability history (breaking changes per year), maintenance activity (last release, bus factor, funding model), framework lock-in risk (does it impose its own data model?), build/install complexity (does it require a separate environment?).

### Gate 4: Performance Benchmark (required for critical paths)
For any dependency touching geospatial, raster, hydrology, climate, or model execution paths: design benchmarks from WEPPpy-representative workloads (not toy examples), require parity assertions (output equivalence, not just "it runs"), measure on production-representative hardware, include memory and I/O telemetry (not runtime alone).

### Gate 5: Marketing Claims vs Evidence
When a dependency is promoted with performance or capability claims: treat marketing copy and institutional endorsements as hypotheses (not evidence), audit source code for claimed capabilities, require reproducible benchmarks before accepting efficiency claims, document which claims are verified, unverified, or contradicted.

## Precedent Registry

| Date | Dependency | Outcome | Evidence |
|------|------------|---------|----------|
| 2026-12 | rosetta-ptf 0.1.0 | Embedded H2/H3 for Forest survey estimates and matching Python wheel for WEPPpy | [comparison and limits](../work-packages/20261229_rosetta_ptf/package.md) |
| 2026-12 | comrak-wasm 0.0.13 | Accept for local MD to HTML rendering with fixed safe options | [Dependency and build evidence](../work-packages/20261226_local_md_html/artifacts/dependency.md) |
| 2026-12 | Auth0 jwt-decode 4.0.0 | Accept for offline public inspection of JWT header and payload | [Dependency and build evidence](../work-packages/20261204_interfaces_utilities/artifacts/jwt-dependency.md) |
| 2026-11 | Comrak via comrak-ext 0.2.8 | accept compatibility candidate for shared Markdown rendering and reviewed Python extensions | `docs/work-packages/20261120_comrak_markdown_migration/artifacts/20261120_dependency_evaluation.md` |
| 2026-11 | MapLibre GL JS 5.24.1 (existing landing dependency) | reuse local lazy underlay; browser/security gates recorded in completed package | `docs/work-packages/20261116_weppcloud_forest_service_basemap/artifacts/renderer_evaluation.md` |
| 2026-11 | joserfc 1.8.0 with Authlib 1.9.1 | conditional candidate; clean build and final scan/gates required | `docs/work-packages/20261110_wepp1_dependency_security_gate/artifacts/20261112_oauth_implementation.md` |
| 2026-11 | libpass 1.9.3 | accept isolated compatibility candidate replacing Passlib; final gates pending | `docs/work-packages/20261110_wepp1_dependency_security_gate/artifacts/20261112_python_compatibility.md` |
| 2026-11 | golang-jwt/jwt/v5 v5.3.1 | accept for stream verification | `docs/work-packages/20261111_status_preflight_websocket_authorization/artifacts/20261111_dependency_evaluation.md` |
| 2026-11 | shapefile 0.9.0 (`shape_parser_cli`) | accept as bounded GDAL/Fiona replacement | `docs/work-packages/20261113_shape_converter_security_conformance/artifacts/20261114_rust_parser_dependency_evaluation.md` |
| 2026-11 | parquet 60.1.0 (`geoparquet_parser_cli`), defaults disabled, Snappy only | conditional acceptance behind owned same-descriptor structural preflight; direct unpreflighted decoding rejected | `docs/work-packages/20261116_vector_upload_normalization/artifacts/20261116_dependency_evaluation.md` |
| 2026-11 | parquet/Arrow 60.1.0 (`parquet_csv_cli`), defaults disabled, Arrow + Snappy | accept standalone evaluation only behind owned preflight and OS limits; 81 third-party packages, Chrono maintenance warning retained; WEPPpy integration deferred | [CSV evaluation decision](../work-packages/20261118_parquet_csv_cli/artifacts/decision.md); [durable contract](../schemas/parquet-csv-cli-contract.md) |
| 2026-03 | raster_tools (USDA RMRS) | defer | `docs/work-packages/20260303_raster_tools_crosswalk_benchmarks/artifacts/adoption_recommendation.md` |

Add new rows as evaluations complete. Link to the work package recommendation artifact, not raw data.

## Work Package Pattern for Evaluations

When an evaluation is warranted, create a scoped work package under `docs/work-packages/` following the standard template. The raster_tools package serves as the reference implementation for the evaluation workflow: cross-walk first, then benchmark only on confirmed overlap.

## References

- Manifesto philosophy: `AGENTIC_AI_SYSTEMS_MANIFESTO.md` section "Own the Stack"
- Existing standards: `docs/standards/`
- Work package process: `docs/work-packages/README.md`
