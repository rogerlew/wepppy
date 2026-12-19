# PASS components v3 release compatibility

**Conformance pending.** The [Forest native contract](forest-native-contract.md#inputs-and-execution) takes precedence for its scope. Apply the native TOML, protected checkout, workload and stage admission rules for Rust. Preserve existing leases, locks and response shapes.


2026-10-09. Roger authorized general-release integration, including Roads and
AgFields composition. Mutation and disturbed-parameterization studies precede
deployment. No production deployment or executable-default change is authorized.

## Metadata and Backward Compatibility

Legacy PASS metadata retains its five-line layout. Version 3 prepends exactly
WEPP_PASS_COMPONENTS 3. Roads climate-token reads and rewrites must skip this
marker, preserve it and every event/component byte, and retain existing climate
identity checks. AgFields must read climate and modeled area from the five
metadata lines following the marker. Reject unsupported component versions;
do not guess offsets or drop the marker. Legacy behavior remains unchanged.

## Native Composition

The matching wepppyo3 reader and combiners are required with wepp_261010,
which replaces the undeployed wepp_261009 distribution without changing this
PASS v3 contract.
All combined ASCII inputs must use the same PASS version and be freshly generated
with the selected model build. Native composition preserves Vr, Qr, Vs and
hourly return weights per the wepppyo3 docs/pass-components-v3.md contract.
There is no Python physical-composition fallback and no Parquet column change.

## Regression and Generated Artifacts

Test version-aware metadata reads, climate rewrites with unchanged component
records, malformed/unknown markers, and legacy inputs. Run Roads and AgFields
regressions plus fresh same-build combined files through the native watershed
reader. Refresh the pinned interchange hash together with its release artifact.
Release provenance must identify the matching reader and model commits.

## AgFields HBP routing

For new sub-field runs and all three AgFields watershed schemes, select HBP explicitly and verify the executable pair supports it before launching WEPP. Sub-field and parent run files must request H*.hbp. Historical published results remain readable. A legacy executable or missing HBP source requires selection of a compatible executable and regeneration of the inputs.

The native AgFields weighted combiner produces a watershed routing input. Its daily routed quantities follow ADR-0018, including sediment mass calculated from source concentration and runoff volume. Preserve component-aware event accounting, physical dates and padding, and verify the resulting binary with its native watershed reader. The combined product is intended exclusively for watershed routing. Independent hillslope restart is outside the production use case.

### AgFields crop-loop PMET assignments

Stage 3 includes a second collapsed card for assigning basal crop coefficient (Kcb) and readily available water fraction (RAWP) by the plant loop ID in the selected WEPP managements. Show each distinct original loop ID once, including loops shared by multiple rotations. Read the actual plant scenarios in the mapped management files. The editor must work for both uploaded files and catalog managements.

Saving a complete set of finite coefficient pairs is an explicit choice to run field Penman–Monteith ET. A project with no saved field assignments retains its existing sub-field ET behavior. Clearing the set restores that behavior. A changed rotation that introduces an unassigned loop requires completing the table before running with saved assignments. Persist assignments independently of management selection. Edits invalidate derived field and watershed results. Preserve saved values on validation failure. Apply existing run access and active-job checks to writes.

The producer must resolve each staged crop back to its original plant loop, generate the exact eight-character aliases and coefficient rows WEPP consumes in its working directory, and make those rows available to field OFEs in synthesized Concept 1 and Hybrid managements. Retain parent coefficients for background OFEs. Validate the generated artifacts for alias collisions and coefficient coverage. Conformance is pending.

Use native aliases of at most eight characters. Keep distinct original loop IDs with identical plant definitions distinguishable when their coefficients differ. Kcb must be nonnegative and RAWP must be in [0, 1]. Reads require run access and rq:status. Writes require run access and rq:enqueue, and fail during an active AgFields job. The server derives IDs from mapped management files. The client supplies IDs and numbers only. Clearing field assignments removes any generated field PMET table on the next run. Published outputs survive and become stale. Mixed hillslopes with field assignments and background OFEs require a parent PMET table, because WEPP selects one ET method per hillslope.


AgFields follows the watershed HBP reader's version rule. Sources share one
supported major version. Each shard uses its own supported minor. The native
combiner writes minor 1 when a positive-area event contributes source
components and minor 0 otherwise. Unsplit contributors supply their runoff
volume and peak. This preserves measured timing while allowing the same
executable to emit either minor for different hillslopes.
