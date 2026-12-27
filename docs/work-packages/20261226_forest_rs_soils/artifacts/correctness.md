# Correctness and user experience review of editable Forest soils

## Metadata

Independent reviewer Codex native_contract, 2026-12-27 UTC. Local review of [20261226_forest_rs_soils](../package.md) on feat/forest-rs-soils. Verified WEPPpy ancestry c2a61084b → 755b596ad → 8393c9b88. Reviewed the subsequent working changes in WEPPpy's forest_rs adapter, Disturbed, Treatments, Soils, Forest admission and preparation paths, alongside wepppyo3 3ca7c77 forest_soils and Forest-RS 962f6446 src/soil_input.rs. See the [decision and reviews](20261226_contract_decision.md), [replays](evidence.md) and [separate security review](security.md).

The [producer contract's publication and operator amendment sections](../../../schemas/forest-rs-soil-producer-contract.md) govern this review. The [generated boundary](../../../schemas/soil-horizon-boundary-contract.md) and [anisotropy](../../../schemas/soil-anisotropy-contract.md) exceptions govern exact clipping and serialization. The [Forest admission contract](../../../schemas/forest-native-contract.md) governs prepared checkouts. This is a feature review. Incident recovery is outside scope.

## User outcome

Editing or removing a specialization must start from the original OFE. WEPPpy prepares the current source and writes a readable YAML and V7778 pair. The installed runner consumes the export. A failed export leaves prior files in place. A stale checkout requires preparation again. Disturbed restores the prior files and assignments on transaction failure. This does not establish crash recovery or atomicity across independent jobs.

## Valid states and user-reachable errors

| State | Validity and expected result | Direct evidence |
| --- | --- | --- |
| Producer absent or legacy .sol project | Valid. Keep existing routing without a YAML requirement. | test_preset_and_default and test_preflight_and_unchanged_checkout in tests/soils/test_forest_rs.py |
| Empty destination or omitted specialization | Valid. Create outputs and retain untreated material. | Independent check COR-01 |
| Populated and edited source | Valid. Apply the replacement once in OFE order. | test_specialization_replaced_before_export_and_reload and stacks.py |
| Empty clone with parent soil | Valid. Resolve the source in the parent. | Independent check COR-02 |
| Blank selector, malformed YAML, traversal or invalid later member | Invalid. Fail before publishing the batch. | test_reject_duplicate_yaml_and_marked_ingest and test_stack_order_exception_and_no_partial_publication |
| Running or failed work | Preserve status and prior usable files. | Disturbed rollback and publication tests cover files. Live job inspection pending. |
| Completed or restored project | Retain visible paired files and verify their binding. | Independent archive and Browse check below |

| Condition | Classification | Required user outcome and basis |
| --- | --- | --- |
| Unsupported preset, unavailable helper or experimental retention | Configuration error | Reject during preflight or source admission under producer scope. |
| Conflicting developed and ordinary OFE bottom conditions, invalid layers or capacity overflow | Invalid model input | Explain export failure and do not publish a partial batch under the operator amendment. |
| Missing or changed prepared sibling | Recoverable checkout error | Request full preparation and preserve checkout bytes under Forest admission. |
| Source edit since preparation | Expected | Full preparation uses the edited source. No-prep keeps its admitted run pair. |
| Replacement failure | Exceptional filesystem failure | Report failure and restore displaced siblings under publication rules. |

## Independent checks and findings

Used the private builds in [the replay environment](evidence.md) with real temporary files. These checks used the native extension, Forest exporter and actual filesystem. The clone used lightweight controller state, the real SoilSummary, texture classifier and Treatments._modify_soil.

| ID | Severity | Reproduction and effect | Correction and disposition |
| --- | --- | --- | --- |
| COR-01 | Medium | Create a 20 mm/h forest treatment using the test_forest_rs._task source at 10 mm/h. Delete the specialization from forest.soil.yaml. Single preparation yielded 10 mm/h. Rebuilding a two-member stack from the edited member raised KeyError on specialization. | profiles.disturb now updates land use only on a present object. Independent recheck restored 10 mm/h for the stack. Regression test_stack_after_removing_specialization checks both members. Resolved. |
| COR-02 | Medium | Put 763002.sol in parent/soils only, point the child SoilSummary to its empty local soils directory and request forest high severity fire. Reading clay before source resolution raised FileNotFoundError. | Treatments now resolves the parent before reading the texture. Independent recheck produced 763002-loam-forest high sev fire.sol and its YAML in the child. Regression test_native_treatment_parent_source checks the value and unchanged parent. Resolved. |

## Generated artifact evidence chain

| Stage | Evidence and result |
| --- | --- |
| Intent | Explicit preset and management mapping test, plus removal and replacement checks. Pass for these inputs. |
| Reloaded state | test_nodb_parquet_reload reads decoded SoilSummary and real Parquet including substituted identities. It uses controller fixtures. Full persisted project reload remains unverified. |
| Intermediate | [Survey and stack reconstruction](evidence.md) compares 121 source profiles and 1,465 stacks with 4,239 OFEs. Zero observed stack differences. |
| Prepared input | replay.py parses p1.sol and runs each selected deck against its original, derived export and direct p1.soil.yaml. Matching input profiles. |
| Execution | Reviewed finalreplay.log and stacks.log in /tmp/forest-soils-task. Within each Cedar and Blackwood hill 1 standard and distributed comparison, the three H1.hbp digests matched. The [retained evidence](evidence.md) lists hashes and periods. |
| User-facing artifacts | Independent local Browse and restored download readback passed for seven files. No live project or watershed-report claim. |

## Artifact observability and review checks

Compared with ordinary Disturbed soil files. Generated soils/1.sol, both forest and hill_11.mofe pairs under soils/, and the p1 pair under wepp/runs/. Used two references to the same treated member. Through tests.rq.test_project_rq_archive.archive_rq_environment, called archive_rq, verified all seven member paths and bytes, overwrote each file, called restore_archive_rq and verified all restored bytes and verify_pairs. Using tests.microservices.test_browse_routes.load_run_browse and TestClient, checked each containing directory listing and downloaded each restored file through its ordinary browse path with ?download. All returned HTTP 200 with identical file content. Used the repository pins comrak-ext 0.2.8 and python-multipart 0.0.31 in a temporary import directory.

- [x] Reviewed input choices separately from project state. Tested actual failures before and after the fixes.
- [x] Checked native contents, restoration and ordinary project routes. The archive fixture substitutes job coordination and the Browse fixture supplies authorization. Neither replaces serialization or file delivery.
- [x] Compared explicit treatment, untreated and mixed cases, rollback and stale-pair diagnostics. Security findings have a separate review.
- [ ] Verify actual service identities, live working and failed jobs, full project persistence and release packaging before deployment. No observability exception is claimed.

## Verdict

**Pass for the bounded local correctness review.** Open findings by severity are high 0, medium 0, low 0. The supported claim is local validation of the listed paths. **Hold release** pending the live observability and environment checks above. No deployment or existing-project repair was reviewed.

Signed by Codex native_contract, 2026-12-27 UTC.
