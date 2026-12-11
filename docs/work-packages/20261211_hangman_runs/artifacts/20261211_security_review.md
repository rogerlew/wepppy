# Security review of Hangman AgFields crop PMET

## Metadata and security triage

Independent reviewer `pmet_security` reviewed working changes on `docs/hangman-runs` on 2026-12-11. The scope covers crop assignment GET/POST, run-scoped NoDb persistence, field management sources, and generated PMET and management files. The dedicated review is required because a public route now reads artifacts and accepts persisted inputs for workers. Impact is medium for artifact integrity. An authorized project may contain linked files from preparation or a prior run.

## Findings

| ID | Severity | Finding and evidence | Required action | Status |
| --- | --- | --- | --- | --- |
| SEC-01 | Medium | Initial `merge_parent_table` and `verify_deck` opened PMET files through symbolic links. Current `pmet.py` checks the final directory entry before reading. `test_field_pmet_rejects_symlink_before_reading` covers the merge. | Retain the guard and regression. | Resolved for table entries |
| SEC-02 | Medium | The PMET paths of `build_rotation_stack` and `concept1_inputs` previously used `Path.write_text` for generated `.man` decks. Both now call `pmet.write_deck`, which atomically replaces the entry without modifying the source inode. | Retain atomic replacement. | Resolved |
| SEC-03 | Medium | `CropRotationManager.resolve_rotation` now checks the resolved project plant path against the expected basename under `plant_files` and requires a regular file before the inventory reads it. | Retain containment and regular-file checks for project plant sources. | Resolved |
| SEC-04 | Low | The initial numeric validation could raise `OverflowError` for a JSON integer exceeding floating-point capacity. Current `pmet.validate` bounds magnitude before calling `math.isfinite`. | Retain the input check and regression. | Resolved |

## Verdict

**Pass.** All four findings were resolved. This review covers the crop PMET change only.

## Surface checks

| Surface | Evidence and disposition |
| --- | --- |
| Valid states and UX | Empty assignments retain the existing workflow. Populated assignments must cover mapped crop loops. Optional missing PMET files remain supported. |
| Authorization and sessions | GET and POST use the shared run authorization helper before data access. Mutation also requires the write scope, run authorization, and feature gate. |
| Secrets and integrations | The change introduces no credentials, outbound fetch, token minting, or additional service. |
| Input and output | Numeric pairs have finite-value and domain checks. The controller uses text and input value properties for displayed names. Native aliases use a fixed hexadecimal format. |
| Filesystem | Checked replacement protects PMET tables and generated field decks. The uploaded management resolver checks containment and file type. |
| Workers and concurrency | Save and enqueue share the submission lock. The mutation rechecks active jobs and compares the submitted previous state under the NoDb lock. |
| Supply chain and containers | The crop editor uses existing dependencies. The separate native HBP release is outside this review. |
| Logging and recovery | Invalid assignments return validation errors. Existing run controls handle authorization and active-job denials. |

## Validation evidence

The candidate test receipt `30948c21b21546b28e3a5e3d67e99d89` reports 145 passed and one skipped. Reviewed `tests/microservices/test_rq_engine_ag_fields_routes.py`, `tests/nodb/mods/test_ag_fields_wepp_runner.py`, the route and worker call sites, and `_regular_destination` and `_replace_generated_text`. The receipt predates the latest defensive edits. An independent local check of the revised candidate confirmed that replacing a hard-linked deck preserved the original file, a regular uploaded plant file resolved successfully, and a symbolic link to an external plant file raised `ValueError`. Source inspection confirmed the final check also rejects nonregular entries.

## Artifact observability, residual risk and sign-off

Generated artifacts include field and integrated `.man` inputs and their `pmetpara.txt` tables in the run tree. The package replay covers model artifact validation. Archive restoration, browser download and deployment are unverified in this independent review. No owner risk acceptance was requested or recorded. Reviewer `pmet_security`, 2026-12-11. Package-owner release sign-off remains pending.
