# RQ Controller State Contract (Draft)
> Proposed additive contract for agent-friendly controller state, parameter metadata, and run orchestration signals.
> **Status:** Draft target profile with row-8 cutover and row-9 operator hardening completed on 2026-04-11; setup discovery, orchestration-read, schema/default metadata, geospatial/upload metadata, and errors/progress/outputs surfaces are implemented (`/api/configs`, `/api/endpoints*`, `/api/runs/{runid}/{config}/pipeline`, `/api/runs/{runid}/{config}/readiness`, `/api/runs/{runid}/{config}/controllers`, `/api/runs/{runid}/{config}/controllers/{controller}/{schema|hints|templates}`, `/api/runs/{runid}/{config}/endpoints`, `/api/runs/{runid}/{config}/endpoints/{operation_id}/{schema|defaults|errors}`, `/api/runs/{runid}/{config}/geospatial-metadata`, `/api/runs/{runid}/{config}/outputs`); remaining additive controller-state surfaces are planned.
> **Hardening track (2026-04-11):** operator-token bootstrap ergonomics, state-revision coherence, and snapshot freshness semantics shipped via `docs/work-packages/20260411_rq_operator_experience_hardening/`.
> **See also:** `docs/schemas/rq-engine-agent-api-contract.md`, `docs/schemas/rq-response-contract.md`, `docs/dev-notes/auth-token.spec.md`

## Purpose
- Provide a canonical API for agents to read current run/controller state without scraping HTML or template bootstrap payloads.
- Expose machine-usable schema metadata (types, ranges, units, enums, hints) so agents can validate and assemble requests before submission.
- Expose orchestration metadata (pipeline order, dependencies, readiness, and actionable next steps) so agents can execute full projects deterministically.

## Scope
- Primary surface is run-scoped, read-only endpoints under rq-engine.
- Covers:
  - setup/bootstrap discovery before a run exists,
  - controller discovery and state,
  - controller-level schema and hints,
  - endpoint-level request schema/defaults,
  - pipeline DAG and readiness,
  - output discovery and recovery metadata.
- Endpoint descriptors MAY include non-run-scoped setup operations (for example
  `create`) so agents can reason about end-to-end workflows without
  switching contracts.
- Does not replace existing mutation endpoints.

## Non-Goals
- This document does not by itself change runtime behavior beyond explicitly implemented roadmap packages.
- No UI rendering prescriptions beyond optional hint metadata.

## Frozen Baseline vs Target Profile
- Current implemented routes are listed in
  `docs/schemas/rq-engine-endpoint-inventory.md`
  with the historical frozen contract baseline in
  `docs/work-packages/20260208_rq_engine_agent_usability/artifacts/route_contract_checklist_20260208.md`.
- `Target profile`: additive post-cutover behavior described in this contract for
  controller-state endpoints and descriptor/schema hardening.
- If target-profile requirements exceed the frozen baseline, implementation
  packages MUST stage those changes behind the roadmap and preserve
  backward-compatible behavior until cutover package
  `20260410_rq_controller_state_contract_cutover`.

## Proposed Endpoint Surface

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/configs` | List create-time config vocabulary with mod implications and regional applicability. |
| `GET` | `/api/configs/{config}` | Return detailed config metadata for one config ID. |
| `GET` | `/api/endpoints` | List non-run-scoped setup operation descriptors available without a `runid/config` context. |
| `GET` | `/api/endpoints/{operation_id}/schema` | Return request schema + operation descriptor for a specific non-run-scoped setup operation. |
| `GET` | `/api/endpoints/{operation_id}/defaults` | Return deployment-scoped defaults for a specific non-run-scoped setup operation. |
| `GET` | `/api/endpoints/{operation_id}/errors` | Return stable error-code taxonomy and recovery mapping for one non-run-scoped operation. |
| `GET` | `/api/runs/{runid}/{config}/controllers` | List available controllers and capabilities for this run. |
| `GET` | `/api/runs/{runid}/{config}/geospatial-metadata` | Return run-resolved geographic constraints (coverage, station catalogs, scale defaults). |
| `GET` | `/api/runs/{runid}/{config}/controllers/{controller}/state` | Return normalized controller state. |
| `GET` | `/api/runs/{runid}/{config}/controllers/{controller}/schema` | Return controller field schema and constraints. |
| `GET` | `/api/runs/{runid}/{config}/controllers/{controller}/hints` | Return optional field/group hint metadata. |
| `GET` | `/api/runs/{runid}/{config}/controllers/{controller}/templates` | Return named templates plus run-resolved defaults. |
| `GET` | `/api/runs/{runid}/{config}/endpoints` | List operation descriptors for invokable run-scoped actions. |
| `GET` | `/api/runs/{runid}/{config}/endpoints/{operation_id}/schema` | Return request schema + operation descriptor for a specific mutation operation. |
| `GET` | `/api/runs/{runid}/{config}/endpoints/{operation_id}/defaults` | Return run-resolved defaults for a specific operation. |
| `GET` | `/api/runs/{runid}/{config}/endpoints/{operation_id}/errors` | Return stable error-code taxonomy and recovery mapping for one operation. |
| `GET` | `/api/runs/{runid}/{config}/pipeline` | Return config/mod-aware execution DAG and step states. |
| `GET` | `/api/runs/{runid}/{config}/readiness` | Return condensed precondition state and `next_actionable_steps`. |
| `GET` | `/api/runs/{runid}/{config}/outputs` | Return discovered artifacts/exports and producer operations. |

## Setup Bootstrap Discovery Requirements
- Agents MUST be able to discover valid `create` configs without external docs.
- `/api/configs` MUST include, at minimum, per-config:
  - `config_id` (canonical create value)
  - `active_mods`
  - `supported_regions`
  - `required_upload_steps`
  - `recommended_for` (short machine-readable use-case tags)
- `rq_engine_create` schema MUST declare `config` as a field and reference this
  catalog (`catalog_url` or equivalent linkage metadata).
- `rq_engine_create` schema SHOULD include either:
  - an explicit `enum` of currently valid config IDs, or
  - `dynamic_enum_from` linkage to `/api/configs`.
- Bootstrap access policy for `/api/configs` MUST be explicit:
  - preferred: readable without bearer run token (`session_cookie_same_origin`
    or open read mode), because this call often happens before run creation;
  - if deployment requires JWT scope, setup docs/descriptor metadata MUST state
    that a pre-run service/user token is required before discovery.

## Run Geospatial Metadata Requirements
- `/api/runs/{runid}/{config}/geospatial-metadata` SHOULD expose:
  - run bounding geometry/extent,
  - DEM coverage status for the run extent,
  - run-resolved defaults for `map_center`, `map_bounds`, `map_zoom`, `csa`,
    and `mcl`,
  - dynamic catalogs or summaries for region-dependent options (for example
    climate station modes, soil datasets).
- Availability timing MUST be explicit:
  - this endpoint SHOULD be callable immediately after `create`/`fork` and
    before first pipeline mutation;
  - if any fields are unavailable pre-prep, payload SHOULD include
    per-field availability state (`available`, `pending`, `unavailable`) and a
    reason code so agents can fall back deterministically.
- Endpoint schema fields that depend on this metadata MUST indicate that they
  are run-resolved constraints (see `constraint_mode` rules below).

## Auth And Access
- Require run access checks consistent with existing run-scoped rq-engine endpoints.
- Proposed read scope:
  - `rq:read` (new scope for read-only metadata/state endpoints).
- Backward-compatible rollout option:
  - accept `rq:status` until tokens are migrated to `rq:read`.
  - `rq:status` aliasing MUST be limited to the read-only endpoints listed in
    `## Proposed Endpoint Surface` in this document.
  - `rq:status` aliasing MUST NOT authorize mutation, export/download, admin, or
    bootstrap-control surfaces outside this proposed read-only endpoint set.
  - aliasing sunset gate: remove `rq:status` alias only after
    `20260410_rq_controller_state_auth_concurrency` records passing auth-scope
    parity tests for `rq:read` on the affected endpoints.
- Session-token compatibility requirement:
  - existing session-token mint flows that currently issue `rq:status`,
    `rq:enqueue`, and `rq:export` MUST continue to read these endpoints during
    rollout (via `rq:status` alias or by adding `rq:read` at mint time).
- Browser cookie/session behavior remains governed by:
  - `docs/schemas/weppcloud-csrf-contract.md`
  - `docs/schemas/weppcloud-session-contract.md`

## Operator Bootstrap And Execution Ergonomics
- API operator flows covered by this contract MUST be executable without
  `wctl`, using standard HTTP clients only.
- The contract surface (`/api/configs` through run-scoped read + mutation
  routes) MUST have at least one documented machine-safe token bootstrap path
  that does not require HTML scraping.
- Machine-safe token bootstrap MUST require a strong authenticated caller
  boundary (authenticated user principal, trusted service principal, or
  equivalent); anonymous minting is prohibited.
- Cookie-auth token bootstrap paths MUST enforce same-origin/CSRF rules per
  `docs/schemas/weppcloud-csrf-contract.md`.
- Machine-safe token bootstrap endpoints MUST be `POST`-only, rate-limited, and
  audited.
- Scope-grant rules for machine-safe bootstrap MUST enforce:
  - `granted_scopes = requested_scopes ∩ authorized_scopes`
  - no silent scope expansion
  - canonical `4xx` rejection for unknown/unauthorized requested scopes
- Browser/session-oriented mint paths MAY coexist for UI traffic but MUST be
  labeled as browser-only in descriptors/docs and MUST provide a machine-safe
  alternative for autonomous operators.
- All operator runbooks for this contract MUST provide:
  - API-only token bootstrap instructions,
  - method/path/status evidence capture with UTC timestamps,
  - redaction rules for credentials/tokens.
- Current baseline note: these bootstrap requirements are target-profile
  requirements owned by `20260411_rq_operator_experience_hardening`; legacy
  session/CSRF bootstrap paths remain interim compatibility behavior until that
  package closes.

### Accepted Auth Modes
- `accepted_auth` values in operation descriptors SHOULD use a stable taxonomy:
  - `bearer_jwt`
  - `rq_token`
  - `session_cookie_same_origin`
  - `captcha`
  - `basic_forward_auth` (for infra-boundary paths only)

## Response And Error Contract
- All keys MUST use `lower_snake_case`.
- Error payload MUST follow `docs/schemas/rq-response-contract.md`.
- Success payloads MUST include:
  - `contract_version`
  - `deployment_revision`
- Run-scoped success payloads MUST include:
  - `run_state_revision`
  - `run_state_domain`
- `run_state_domain` MUST be one of:
  - `orchestration`
  - `metadata`
  - `outputs`
- Run-scoped snapshot read payloads SHOULD include `run_state_vector` with:
  - `orchestration_revision`
  - `metadata_revision`
  - `outputs_revision`
- Rollout semantics for `run_state_vector`:
  - before `20260411_rq_operator_experience_hardening` closes: `SHOULD`;
  - after `20260411_rq_operator_experience_hardening` closes: `MUST`.
- When `run_state_vector` is present, `run_state_revision` MUST equal the
  revision for `run_state_domain`.
  Example (minimal):
  ```json
  {
    "run_state_domain": "orchestration",
    "run_state_revision": "runstate:abc123:o481",
    "run_state_vector": {
      "orchestration_revision": "runstate:abc123:o481",
      "metadata_revision": "runstate:abc123:m133",
      "outputs_revision": "runstate:abc123:y019"
    }
  }
  ```
- Payloads that expose mutable state or schemas MUST include:
  - `state_version` (for state payloads)
  - `schema_version` (for schema payloads)
- Snapshot-producing read endpoints (`controller/state`, `pipeline`, `readiness`,
  `geospatial-metadata`, `outputs`) MUST include:
  - `updated_at`
  - `etag`
- `updated_at` semantics are strict:
  - MUST be RFC3339 UTC (`...Z`);
  - MUST represent snapshot materialization time for the returned payload (not
    request-serve time);
  - MUST remain stable while the relevant domain `run_state_revision` is
    unchanged;
  - MUST NOT be `null`;
  - MUST NOT use epoch sentinel values such as `1970-01-01T00:00:00Z`.
- Snapshot-producing read endpoints MUST include:
  - `data_state` (`materialized`, `not_materialized`, `pending`, `stale`,
    `error`)
  - `data_updated_at` (RFC3339 UTC when materialized/stale; `null` allowed only
    for `not_materialized`/`pending`; for `error`, MUST be the timestamp of the
    most recent failed materialization attempt and MUST NOT be `null`)
  Example (outputs not generated yet):
  ```json
  {
    "updated_at": "2026-04-11T04:15:05Z",
    "data_state": "not_materialized",
    "data_updated_at": null
  }
  ```
  Example (`data_state=error`):
  ```json
  {
    "updated_at": "2026-04-11T04:19:02Z",
    "data_state": "error",
    "data_updated_at": "2026-04-11T04:19:02Z"
  }
  ```
- `deployment_revision` and `run_state_revision` have distinct semantics:
  - `deployment_revision`: deployment/configuration snapshot revision.
  - `run_state_revision`: domain-scoped run-state snapshot revision identified
    by `run_state_domain`.
- Non-run-scoped setup endpoints MAY omit `run_state_revision`.
- For each domain, `run_state_revision` MUST change whenever a mutation or
  background job changes state visible in that domain.
- Clients that compose multi-endpoint reads SHOULD verify:
  - `deployment_revision` stability,
  - stability of the relevant domain revision(s) in `run_state_vector` (or
    `run_state_revision` + `run_state_domain` when vector is absent).

## Orchestration Requirements (Agent-Critical)
- Pipeline endpoint MUST expose:
  - ordered DAG (`depends_on`, `blocks`),
  - step execution state,
  - precondition status,
  - last attempt status and error summary,
  - endpoint/method binding for each step.
- Readiness endpoint MUST expose:
  - cross-controller precondition summary,
  - mod-aware context,
  - deterministic `next_actionable_steps`,
  - explicit invalidation lineage for recently invalidated steps.
- Readiness blockers MUST be join-safe:
  - `blocking_issues[].issue_id` is canonical.
  - `ineligible_operations[].blocked_by_issue_ids[]` MUST reference those
    issue IDs directly.
  - `blocking_issues[].code` is classification metadata only and MUST NOT be
    used as the join key.
- Blocking issues with `severity=error` MUST include `recovery_actions[]`
  entries with concrete `operation_id` and `required_fields` so remediation is
  machine-executable.
- Endpoint schema/default endpoints MUST be operation-centric (not only controller-centric), because endpoint payloads can span multiple controllers.

## Canonical Identifier Model
- `operation_id` is the canonical join key across discovery, pipeline,
  readiness, and OpenAPI.
- `operation_id` MUST match rq-engine OpenAPI operation IDs for implemented
  routes and therefore use the `rq_engine_` prefix.
- For proposed routes that are not yet in OpenAPI, the `operation_id` values in
  this contract are reserved IDs and MUST be used unchanged when those routes
  are implemented.
- Path exceptions (for example canonical `POST /create/` with runtime alias
  `/api/create/`) do not change `operation_id` naming requirements.
- `step_id` is a stable workflow-node key in the pipeline DAG.
- A pipeline step MUST carry both:
  - `step_id` (workflow node identity)
  - `operation_id` (invokable operation identity)

## Operation Descriptor Requirements
- Endpoint discovery payloads MUST include executable descriptor details for each
  operation.
- Descriptor shape is endpoint-family specific:
  - endpoint catalog payloads (`/api/endpoints`,
    `/api/runs/{runid}/{config}/endpoints`) MUST inline descriptor fields under
    each `operations[]` entry.
  - endpoint schema/default payloads MUST include an `operation_descriptor`
    object containing the same descriptor field set for the requested
    operation.
- Descriptor field set MUST include:
  - `operation_id`, `method`, `path`
  - `run_scoped` boolean
  - `accepted_auth` modes (for example bearer JWT, session-cookie, CAPTCHA)
  - `auth_requirements` keyed by auth mode for mode-specific requirements (for
    example required scopes for bearer/rq_token modes, same-origin checks for
    session-cookie mode, CAPTCHA challenge requirement)
  - `content_types` and upload `file_fields` (if multipart)
  - conditional field requirements (`required_if`, `available_if`)
  - scope requirements MUST be declared only under `auth_requirements` (do not
    duplicate as top-level `required_scope`)
  - `error_catalog_url` for operation-scoped machine-readable error taxonomy
  - `write_precondition` object for optimistic concurrency policy:
    - `required`
    - `accepted` (`x_run_state_match`, `expected_run_state_revision`)
    - `conflict_status_code`
    - `conflict_error_code`
  - `idempotency_policy` for mutating operations:
    - `supported`
    - `key_locations` (for example `header:Idempotency-Key`)
    - `dedupe_window_seconds`
    - `replay_behavior` (`return_original_success`, `reject_duplicate`, `not_supported`)
    - `duplicate_replay_status_code` (required when `replay_behavior=reject_duplicate`)
    - `duplicate_replay_error_code` (required when `replay_behavior=reject_duplicate`)
    - `mismatch_status_code`
    - `mismatch_error_code`
  - `execution_mode` (`sync`, `async`, `sync_redirect`)
  - `returns_job` and `job_key` (if applicable)
  - `success_status_codes`
  - `response_mode` (`json`, `file`, `redirect`, `mixed`)
  - `result_contract` describing required success payload fields and next action
    semantics for the declared execution mode
  - Async `result_contract` MUST include canonical polling status sets:
    - `status_field`
    - `non_terminal_statuses`
    - `terminal_success_statuses`
    - `terminal_failure_statuses`
    - `suggested_poll_interval_seconds`
    - optional `progress_field` when operation reports progress
  - `estimated_duration` for planning/polling ergonomics:
    - `bucket` (`fast`, `medium`, `slow`, `very_slow`)
    - `typical_seconds`
  - `batch_mode_behavior` / `base_project_behavior` when behavior diverges
  - `mutates_controllers` and `invalidates_steps`
- For routes already frozen in
  `docs/work-packages/20260208_rq_engine_agent_usability/artifacts/route_contract_checklist_20260208.md`,
  descriptors MUST preserve checklist semantics for auth mode, required scope,
  execution class, and required success status codes.
- Post-cutover baseline (`20260410_rq_controller_state_contract_cutover`,
  closed 2026-04-11): mutating-vs-read-only classification is sourced from the
  frozen checklist artifact and enforced by descriptor/OpenAPI parity tests.

## Pipeline Step Identity
- Step IDs are stable contract keys, not display labels.
- The pipeline response is config/mod-aware; absent steps are intentionally
  unavailable for the current run.
- Pipeline step ID vocabulary (comprehensive baseline for DAG-executable
  pipeline nodes):

| Step ID | Canonical Operation ID | Typical Endpoint | Category |
|---|---|---|---|
| `upload-dem` | `rq_engine_upload_dem` | `/api/runs/{runid}/{config}/tasks/upload-dem/` | Watershed prep |
| `fetch-dem-and-build-channels` | `rq_engine_fetch_dem_and_build_channels` | `/api/runs/{runid}/{config}/fetch-dem-and-build-channels` | Watershed prep |
| `set-outlet` | `rq_engine_set_outlet` | `/api/runs/{runid}/{config}/set-outlet` | Watershed prep |
| `build-subcatchments-and-abstract-watershed` | `rq_engine_build_subcatchments_and_abstract_watershed` | `/api/runs/{runid}/{config}/build-subcatchments-and-abstract-watershed` | Watershed prep |
| `build-landuse` | `rq_engine_build_landuse` | `/api/runs/{runid}/{config}/build-landuse` | Core build |
| `build-soils` | `rq_engine_build_soils` | `/api/runs/{runid}/{config}/build-soils` | Core build |
| `build-climate` | `rq_engine_build_climate` | `/api/runs/{runid}/{config}/build-climate` | Core build |
| `prep-wepp-watershed` | `rq_engine_prep_wepp_watershed` | `/api/runs/{runid}/{config}/prep-wepp-watershed` | Core build |
| `run-wepp` | `rq_engine_run_wepp` | `/api/runs/{runid}/{config}/run-wepp` | Core run |
| `run-wepp-watershed` | `rq_engine_run_wepp_watershed` | `/api/runs/{runid}/{config}/run-wepp-watershed` | Core run |
| `upload-cli` | `rq_engine_upload_cli` | `/api/runs/{runid}/{config}/tasks/upload-cli/` | Climate variant |
| `upload-sbs` | `rq_engine_upload_sbs` | `/api/runs/{runid}/{config}/tasks/upload-sbs/` | Disturbed/BAER variant |
| `upload-cover-transform` | `rq_engine_upload_cover_transform` | `/api/runs/{runid}/{config}/tasks/upload-cover-transform` | Disturbed/BAER variant |
| `build-rusle` | `rq_engine_build_rusle` | `/api/runs/{runid}/{config}/build-rusle` | Mod build |
| `build-treatments` | `rq_engine_build_treatments` | `/api/runs/{runid}/{config}/build-treatments` | Mod build |
| `prepare-roads` | `rq_engine_prepare_roads` | `/api/runs/{runid}/{config}/prepare-roads` | Roads build |
| `run-roads` | `rq_engine_run_roads` | `/api/runs/{runid}/{config}/run-roads` | Roads run |
| `run-rhem` | `rq_engine_run_rhem` | `/api/runs/{runid}/{config}/run-rhem` | Mod run |
| `run-swat` | `rq_engine_run_swat` | `/api/runs/{runid}/{config}/run-swat` | Mod run |
| `run-ash` | `rq_engine_run_ash` | `/api/runs/{runid}/{config}/run-ash` | Disturbed/BAER run |
| `run-debris-flow` | `rq_engine_run_debris_flow` | `/api/runs/{runid}/{config}/run-debris-flow` | Disturbed/BAER run |
| `run-omni` | `rq_engine_run_omni` | `/api/runs/{runid}/{config}/run-omni` | OMNI run |
| `run-omni-contrasts` | `rq_engine_run_omni_contrasts` | `/api/runs/{runid}/{config}/run-omni-contrasts` | OMNI run |
| `acquire-openet-ts` | `rq_engine_acquire_openet_ts` | `/api/runs/{runid}/{config}/acquire-openet-ts` | Data acquisition |
| `acquire-rap-ts` | `rq_engine_acquire_rap_ts` | `/api/runs/{runid}/{config}/acquire-rap-ts` | Data acquisition |
| `acquire-polaris` | `rq_engine_acquire_polaris` | `/api/runs/{runid}/{config}/acquire-polaris` | Data acquisition |
| `run-wepp-npprep` | `rq_engine_run_wepp_npprep` | `/api/runs/{runid}/{config}/run-wepp-npprep` | Bootstrap/no-prep run |
| `run-wepp-watershed-noprep` | `rq_engine_run_wepp_watershed_noprep` | `/api/runs/{runid}/{config}/run-wepp-watershed-no-prep` | Bootstrap/no-prep run |
| `run-swat-noprep` | `rq_engine_run_swat_noprep` | `/api/runs/{runid}/{config}/run-swat-noprep` | Bootstrap/no-prep run |

- `pipeline.steps[]` for a specific `runid/config` MUST be a deterministic subset
  of this vocabulary.
- `pipeline.steps[]` MUST NOT include non-pipeline lifecycle/auth/export/report
  operations.
- `step_id` values are authoritative for DAG orchestration.

### Non-Pipeline Run-Scoped Operations (Orchestration-Relevant Subset)

The operation IDs below are a non-exhaustive subset of run-scoped actions
discoverable from `/api/runs/{runid}/{config}/endpoints`. They are listed here
because they are common orchestration-adjacent operations, but they are not
pipeline DAG nodes and MUST NOT appear in `pipeline.steps[]`.

For the exhaustive current run-scoped inventory baseline, use:
- `docs/schemas/rq-engine-endpoint-inventory.md`
- `docs/work-packages/20260208_rq_engine_agent_usability/artifacts/route_contract_checklist_20260208.md`

| Canonical Operation ID | Typical Endpoint | Class |
|---|---|---|
| `rq_engine_update_swat_print_prt` | `/api/runs/{runid}/{config}/swat/print-prt` | Config mutation |
| `rq_engine_update_swat_print_prt_meta` | `/api/runs/{runid}/{config}/swat/print-prt/meta` | Config mutation |
| `rq_engine_run_omni_contrasts_dry_run` | `/api/runs/{runid}/{config}/run-omni-contrasts-dry-run` | Read-only analysis |
| `rq_engine_delete_omni_contrasts` | `/api/runs/{runid}/{config}/delete-omni-contrasts` | Lifecycle mutation |
| `rq_engine_post_dss_export` | `/api/runs/{runid}/{config}/post-dss-export-rq` | Export/data job |
| `rq_engine_export_features_submit` | `/api/runs/{runid}/{config}/export/features` | Export job |
| `rq_engine_fork_project` | `/api/runs/{runid}/{config}/fork` | Run lifecycle |
| `rq_engine_archive_run` | `/api/runs/{runid}/{config}/archive` | Run lifecycle |
| `rq_engine_restore_archive` | `/api/runs/{runid}/{config}/restore-archive` | Run lifecycle |
| `rq_engine_delete_archive` | `/api/runs/{runid}/{config}/delete-archive` | Run lifecycle |
| `rq_engine_bootstrap_enable` | `/api/runs/{runid}/{config}/bootstrap/enable` | Bootstrap lifecycle |
| `rq_engine_bootstrap_checkout` | `/api/runs/{runid}/{config}/bootstrap/checkout` | Bootstrap lifecycle |
| `rq_engine_bootstrap_mint_token` | `/api/runs/{runid}/{config}/bootstrap/mint-token` | Bootstrap lifecycle |
| `rq_engine_issue_session_token` | `/api/runs/{runid}/{config}/session-token` | Session/auth bridge |

- When new agent-facing run-scoped routes are added to the frozen route
  checklist, this section SHOULD be reviewed and updated when needed to keep
  orchestration-relevant subset coverage accurate.

### Watershed Map Input Normalization

For `POST /api/runs/{runid}/{config}/fetch-dem-and-build-channels`:
- `set_extent_mode` `0` and `1` MUST accept `map_bounds` as the only required
  map geometry field.
- When `map_center` is omitted, the backend MUST derive it as bbox midpoint:
  `[(left+right)/2, (bottom+top)/2]`.
- When `map_zoom` is omitted, the backend MUST derive a fit zoom from
  `map_bounds` using the canonical map extent zoom helper.
- When `map_center` and/or `map_zoom` are provided, explicit values MUST take
  precedence over derived values.
- `set_extent_mode` `2` uses `map_object.extent` and `3` uses the installed
  raster bounds. After normalization, configured spatial checks
  follow [the channel delineation map boundary contract](channel-delineation-map-boundary-contract.md).

## Step Execution Semantics
- Each pipeline step SHOULD include:
  - `execution_mode`: `sync` or `async`
  - `allow_rerun`: boolean indicating whether rerun is contract-allowed
  - `parallel_group`: optional stable key identifying parallel-safe cohorts
- `status` MUST be one of:
  - `pending`
  - `blocked`
  - `ready`
  - `running`
  - `completed`
  - `failed`
  - `canceled`
  - `skipped`
- Terminal step statuses are:
  - `completed`, `failed`, `canceled`, `skipped`
- For `async` steps in `running` state, payload SHOULD include `active_job_id`.
- For `sync` steps, `active_job_id` MUST be absent.
- `active_job_id` is advisory metadata, not an authoritative lock signal.
- Clients/UI MUST NOT disable controls solely because `active_job_id` is
  non-null.
- Disable/run-gating decisions MUST use canonical step/job status semantics
  (`status`, `can_run_now`, preconditions, and terminal job outcomes), because
  `active_job_id` can be transiently stale under distributed lock/retry races.
- If `last_attempt.outcome` is present, it MUST be one of:
  - `finished`
  - `failed`
  - `stopped`
  - `canceled`
- `can_run_now` MUST be true only when `status=ready` and
  `preconditions_met=true`.
- When a previously `completed` step becomes `ready` because of downstream
  invalidation, pipeline/readiness payloads MUST expose the cause via
  `recent_invalidations` and/or per-step `invalidated_by_operation_id`.
- Parallel execution is opt-in only.
- Agents SHOULD treat steps as parallel-safe only when:
  - dependencies are satisfied,
  - no `blocks` edge exists between them,
  - both steps declare the same non-empty `parallel_group`.
- If `parallel_group` is absent, clients SHOULD assume sequential execution for
  safety.
- Clients MUST NOT infer parallel safety from similar dependency graphs alone.

### Pipeline Status Transition Table

| Current | Allowed Next |
|---|---|
| `pending` | `ready`, `blocked`, `skipped` |
| `blocked` | `ready`, `skipped` |
| `ready` | `running`, `skipped` |
| `running` | `completed`, `failed`, `canceled` |
| `failed` | `ready`, `skipped` |
| `canceled` | `ready`, `skipped` |
| `completed` | `ready` (only if invalidated and `allow_rerun=true`) |
| `skipped` | *(terminal; no transitions)* |

## Mutation Result Contract (Normative)

This section specifies the cutover baseline for controller-state mutation
result behavior. Roadmap row 8
(`20260410_rq_controller_state_contract_cutover`) closed on 2026-04-11.
Legacy success payload variants documented in the 2026-02-08 freeze artifacts
remain historical references and are not the normative target profile.

| `execution_mode` | Required Success Fields | Next Action Contract |
|---|---|---|
| `async` | `job_id` or `job_ids`, `status_url`, `message` | Poll `status_url` (or `next_poll_url`) at `suggested_poll_interval_seconds` until `jobstatus.status` is in configured terminal statuses. |
| `sync` | `message` (and optional `result`) | Treat HTTP 2xx as terminal success. |
| `sync_redirect` | `message`, `result.run_context.*`, redirect target (`redirect_url` and/or `Location` header) | Use `result.run_context` as canonical machine source; redirect is optional UX/navigation signal. |

- Operation descriptors MUST include a `result_contract` object that encodes this
  mode-specific behavior without client heuristics.

### Canonical Async Poll Status Values

- `jobstatus.status` success payload values are constrained to:
  - `queued`
  - `started`
  - `deferred`
  - `scheduled`
  - `finished`
  - `failed`
  - `stopped`
  - `canceled`
- Non-terminal statuses:
  - `queued`, `started`, `deferred`, `scheduled`
- `deferred` remains a raw non-terminal RQ status, but it is an interactive
  retry boundary. Shared WEPPcloud controllers display the status and job link,
  stop indefinite polling, enable the ordinary command, and let the authorized
  submission endpoint conditionally cancel the superseded deferred workflow.
  `queued`, `started`, and `scheduled` continue polling and remain active.
- Terminal success status:
  - `finished`
- Terminal failure statuses:
  - `failed`, `stopped`, `canceled`
- `jobstatus` SHOULD expose progress for long-running jobs:
  - `progress.completed`
  - `progress.total`
  - `progress.unit`
  - `progress.percent`
  - `progress.updated_at`

### Setup/Fork Run Context Requirements

- Operations that create or fork a run MUST return:
  - `result.run_context.runid`
  - `result.run_context.config`
  - `result.run_context.run_url`
  - `result.run_context.run_api_base_url`
  - `result.run_context.endpoints_url`
  - `result.run_context.pipeline_url`
  - `result.run_context.readiness_url`
  - `result.run_context.outputs_url`

## Controller Registry Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "runid": "abc123",
  "config": "disturbed9002_wbt",
  "active_mods": ["disturbed", "wepp"],
  "endpoints_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints",
  "pipeline_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/pipeline",
  "readiness_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/readiness",
  "outputs_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/outputs",
  "controllers": [
    {
      "name": "roads",
      "enabled": true,
      "state_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/controllers/roads/state",
      "schema_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/controllers/roads/schema",
      "hints_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/controllers/roads/hints",
      "templates_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/controllers/roads/templates"
    }
  ]
}
```

## Controller State Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "controller": "roads",
  "state_version": 1,
  "schema_version": 1,
  "controller_version": "2026.04.10",
  "updated_at": "2026-04-10T10:22:31Z",
  "etag": "W/\"roads:abc123:6f58d0\"",
  "fields": {
    "enabled": true,
    "road_width_m": 4.5,
    "slope_range": [0.0, 45.0]
  },
  "warnings": []
}
```

## Controller Schema Payload

- Field constraints MUST declare `constraint_mode`:
  - `static`: invariant constraint bundled with schema version.
  - `run_resolved`: constraint resolved from current run/geography/state and
    therefore tied to `run_state_revision`.
- When `constraint_mode=run_resolved`, field metadata SHOULD include:
  - `constraint_source` (for example `geospatial_metadata`, `controller_state`)
  - `resolved_at` (timestamp used to derive dynamic options)

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "controller": "climate",
  "schema_version": 1,
  "fields": {
    "climate_mode": {
      "type": "integer",
      "required": true,
      "constraint_mode": "run_resolved",
      "constraint_source": "geospatial_metadata",
      "resolved_at": "2026-04-10T10:22:28Z",
      "enum": [0, 2, 3, 5, 6, 11],
      "enum_labels": {
        "0": "Vanilla (synthetic CLIGEN)",
        "2": "Observed (station file)",
        "3": "Future MACA CMIP5",
        "5": "Stochastic PRISM",
        "6": "Observed Database",
        "11": "GridMet+PRISM"
      },
      "enum_available": [0, 5, 6, 11],
      "enum_requires": {
        "2": ["observed_start_year", "observed_end_year"],
        "11": ["observed_start_year", "observed_end_year"],
        "3": ["future_start_year", "future_end_year"]
      }
    },
    "climatestation": {
      "type": "string",
      "required": false,
      "constraint_mode": "run_resolved",
      "constraint_source": "geospatial_metadata",
      "available_if": {
        "field": "climate_mode",
        "op": "in",
        "value": [2, 6]
      }
    }
  }
}
```

## Run-Scoped Endpoint Catalog Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "operations": [
    {
      "operation_id": "rq_engine_geospatial_metadata",
      "run_scoped": true,
      "method": "GET",
      "path": "/api/runs/{runid}/{config}/geospatial-metadata",
      "accepted_auth": ["bearer_jwt", "session_cookie_same_origin"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_scope": ["rq:read"]
        },
        "session_cookie_same_origin": {
          "same_origin_required": true
        }
      },
      "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_geospatial_metadata/errors",
      "write_precondition": {
        "required": false,
        "accepted": [],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": false,
        "key_locations": [],
        "dedupe_window_seconds": 0,
        "replay_behavior": "return_original_success",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "sync",
      "returns_job": false,
      "job_key": null,
      "content_types": ["application/json"],
      "file_fields": [],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "sync_result",
        "required_response_fields": ["dem_coverage", "recommended_defaults"],
        "terminal_signal": "http_status_2xx"
      },
      "estimated_duration": {
        "bucket": "fast",
        "typical_seconds": 1
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "allowed",
      "mutates_controllers": [],
      "invalidates_steps": []
    },
    {
      "operation_id": "rq_engine_build_climate",
      "run_scoped": true,
      "method": "POST",
      "path": "/api/runs/{runid}/{config}/build-climate",
      "accepted_auth": ["bearer_jwt"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_scope": ["rq:enqueue"]
        }
      },
      "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_build_climate/errors",
      "write_precondition": {
        "required": true,
        "accepted": ["x_run_state_match", "expected_run_state_revision"],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": true,
        "key_locations": ["header:Idempotency-Key"],
        "dedupe_window_seconds": 86400,
        "replay_behavior": "return_original_success",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "async",
      "returns_job": true,
      "job_key": "build_climate_rq",
      "content_types": ["application/json", "application/x-www-form-urlencoded"],
      "file_fields": [],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "async_job",
        "required_response_fields": ["job_id", "status_url", "message"],
        "next_poll_url_field": "status_url",
        "terminal_signal": "jobstatus.status in terminal_*_statuses",
        "status_field": "status",
        "non_terminal_statuses": ["queued", "started", "deferred", "scheduled"],
        "terminal_success_statuses": ["finished"],
        "terminal_failure_statuses": ["failed", "stopped", "canceled"],
        "suggested_poll_interval_seconds": 5,
        "progress_field": "progress"
      },
      "estimated_duration": {
        "bucket": "medium",
        "typical_seconds": 120
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "allowed",
      "mutates_controllers": ["climate"],
      "invalidates_steps": ["run-wepp", "run-wepp-watershed"]
    },
    {
      "operation_id": "rq_engine_upload_sbs",
      "run_scoped": true,
      "method": "POST",
      "path": "/api/runs/{runid}/{config}/tasks/upload-sbs/",
      "accepted_auth": ["bearer_jwt"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_scope": ["rq:enqueue"]
        }
      },
      "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_upload_sbs/errors",
      "write_precondition": {
        "required": true,
        "accepted": ["x_run_state_match", "expected_run_state_revision"],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": true,
        "key_locations": ["header:Idempotency-Key"],
        "dedupe_window_seconds": 86400,
        "replay_behavior": "return_original_success",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "sync",
      "returns_job": false,
      "job_key": null,
      "content_types": ["multipart/form-data"],
      "file_fields": [
        {
          "name": "input_upload_sbs",
          "required": true,
          "allowed_extensions": [".tif", ".tiff", ".asc"],
          "allowed_media_types": ["image/tiff", "application/x-aaigrid"],
          "max_bytes": 209715200,
          "crs_requirements": {
            "mode": "must_align_with_dem",
            "allow_reprojection": true
          },
          "extent_requirements": {
            "mode": "must_cover_watershed_extent"
          },
          "resolution_requirements": {
            "mode": "within_dem_resolution_tolerance"
          },
          "value_semantics": {
            "classification_type": "burn_severity",
            "allowed_value_map": {
              "0": "unburned",
              "1": "low",
              "2": "moderate",
              "3": "high"
            }
          }
        }
      ],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "sync_result",
        "required_response_fields": ["message"],
        "terminal_signal": "http_status_2xx"
      },
      "estimated_duration": {
        "bucket": "fast",
        "typical_seconds": 8
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "allowed",
      "mutates_controllers": ["disturbed", "soils", "landuse"],
      "invalidates_steps": ["build-soils", "build-landuse", "run-wepp", "run-wepp-watershed"]
    },
    {
      "operation_id": "rq_engine_fork_project",
      "run_scoped": true,
      "method": "POST",
      "path": "/api/runs/{runid}/{config}/fork",
      "accepted_auth": ["bearer_jwt", "captcha"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_scope": ["rq:enqueue"]
        },
        "captcha": {
          "challenge_required": true,
          "requires_public_run": true,
          "required_if_no_valid_bearer": true
        }
      },
      "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_fork_project/errors",
      "write_precondition": {
        "required": true,
        "accepted": ["x_run_state_match", "expected_run_state_revision"],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": true,
        "key_locations": ["header:Idempotency-Key"],
        "dedupe_window_seconds": 86400,
        "replay_behavior": "return_original_success",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "async",
      "returns_job": true,
      "job_key": "fork_rq",
      "content_types": ["application/json", "application/x-www-form-urlencoded"],
      "file_fields": [],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "async_job",
        "required_response_fields": [
          "job_id",
          "status_url",
          "message",
          "result.run_context.runid",
          "result.run_context.config",
          "result.run_context.run_url",
          "result.run_context.run_api_base_url",
          "result.run_context.endpoints_url",
          "result.run_context.pipeline_url",
          "result.run_context.readiness_url",
          "result.run_context.outputs_url"
        ],
        "next_poll_url_field": "status_url",
        "terminal_signal": "jobstatus.status in terminal_*_statuses",
        "status_field": "status",
        "non_terminal_statuses": ["queued", "started", "deferred", "scheduled"],
        "terminal_success_statuses": ["finished"],
        "terminal_failure_statuses": ["failed", "stopped", "canceled"],
        "suggested_poll_interval_seconds": 4
      },
      "estimated_duration": {
        "bucket": "medium",
        "typical_seconds": 45
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "allowed",
      "mutates_controllers": [],
      "invalidates_steps": []
    },
    {
      "operation_id": "rq_engine_issue_session_token",
      "run_scoped": true,
      "method": "POST",
      "path": "/api/runs/{runid}/{config}/session-token",
      "accepted_auth": ["bearer_jwt", "session_cookie_same_origin"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_scope": ["rq:status"]
        },
        "session_cookie_same_origin": {
          "same_origin_required": true,
          "public_run_fallback": true
        }
      },
      "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_issue_session_token/errors",
      "write_precondition": {
        "required": false,
        "accepted": ["x_run_state_match", "expected_run_state_revision"],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": true,
        "key_locations": ["header:Idempotency-Key"],
        "dedupe_window_seconds": 86400,
        "replay_behavior": "reject_duplicate",
        "duplicate_replay_status_code": 409,
        "duplicate_replay_error_code": "idempotency_replay_rejected",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "sync",
      "returns_job": false,
      "job_key": null,
      "content_types": ["application/json"],
      "file_fields": [],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "sync_result",
        "required_response_fields": ["message", "result.token"],
        "terminal_signal": "http_status_2xx"
      },
      "estimated_duration": {
        "bucket": "fast",
        "typical_seconds": 1
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "allowed",
      "mutates_controllers": [],
      "invalidates_steps": []
    }
  ]
}
```

## Setup Endpoint Catalog Payload (Non-Run-Scoped)

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "operations": [
    {
      "operation_id": "rq_engine_list_configs",
      "run_scoped": false,
      "method": "GET",
      "path": "/api/configs",
      "accepted_auth": ["bearer_jwt"],
      "auth_requirements": {
        "bearer_jwt": {
          "required_any_scope": ["rq:read", "rq:status"]
        }
      },
      "error_catalog_url": "/api/endpoints/rq_engine_list_configs/errors",
      "write_precondition": {
        "required": false,
        "accepted": [],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": false,
        "key_locations": [],
        "dedupe_window_seconds": 0,
        "replay_behavior": "return_original_success",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "sync",
      "returns_job": false,
      "job_key": null,
      "content_types": ["application/json"],
      "file_fields": [],
      "success_status_codes": [200],
      "response_mode": "json",
      "result_contract": {
        "kind": "sync_result",
        "required_response_fields": ["configs"],
        "terminal_signal": "http_status_2xx"
      },
      "estimated_duration": {
        "bucket": "fast",
        "typical_seconds": 1
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "n/a",
      "mutates_controllers": [],
      "invalidates_steps": []
    },
    {
      "operation_id": "rq_engine_create",
      "run_scoped": false,
      "method": "POST",
      "path": "/create/",
      "config_catalog_url": "/api/configs",
      "accepted_auth": ["rq_token", "bearer_jwt", "session_cookie_same_origin", "captcha"],
      "auth_requirements": {
        "rq_token": {
          "required_scope": ["rq:enqueue"]
        },
        "bearer_jwt": {
          "required_scope": ["rq:enqueue"]
        },
        "session_cookie_same_origin": {
          "same_origin_required": true
        },
        "captcha": {
          "challenge_required": true,
          "required_if_no_authenticated_token": true
        }
      },
      "error_catalog_url": "/api/endpoints/rq_engine_create/errors",
      "write_precondition": {
        "required": false,
        "accepted": [],
        "conflict_status_code": 409,
        "conflict_error_code": "stale_run_state"
      },
      "idempotency_policy": {
        "supported": false,
        "key_locations": [],
        "dedupe_window_seconds": 0,
        "replay_behavior": "not_supported",
        "mismatch_status_code": 409,
        "mismatch_error_code": "idempotency_key_conflict"
      },
      "execution_mode": "sync_redirect",
      "returns_job": false,
      "job_key": null,
      "content_types": ["application/json", "application/x-www-form-urlencoded", "multipart/form-data"],
      "file_fields": [],
      "success_status_codes": [303],
      "response_mode": "redirect",
      "result_contract": {
        "kind": "sync_redirect",
        "required_response_fields": [],
        "location_header_required": true,
        "terminal_signal": "http_status_303"
      },
      "estimated_duration": {
        "bucket": "fast",
        "typical_seconds": 2
      },
      "batch_mode_behavior": "n/a",
      "base_project_behavior": "creates_new_run",
      "mutates_controllers": [],
      "invalidates_steps": []
    }
  ]
}
```

## Endpoint Schema Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "operation_id": "rq_engine_run_wepp",
  "run_scoped": true,
  "method": "POST",
  "path": "/api/runs/{runid}/{config}/run-wepp",
  "operation_descriptor": {
    "accepted_auth": ["bearer_jwt"],
    "auth_requirements": {
      "bearer_jwt": {
        "required_scope": ["rq:enqueue"]
      }
    },
    "error_catalog_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/endpoints/rq_engine_run_wepp/errors",
    "write_precondition": {
      "required": true,
      "accepted": ["x_run_state_match", "expected_run_state_revision"],
      "conflict_status_code": 409,
      "conflict_error_code": "stale_run_state"
    },
    "idempotency_policy": {
      "supported": true,
      "key_locations": ["header:Idempotency-Key"],
      "dedupe_window_seconds": 86400,
      "replay_behavior": "return_original_success",
      "mismatch_status_code": 409,
      "mismatch_error_code": "idempotency_key_conflict"
    },
    "execution_mode": "async",
    "returns_job": true,
    "job_key": "run_wepp_rq",
    "content_types": ["application/json", "application/x-www-form-urlencoded"],
    "file_fields": [],
    "success_status_codes": [200],
    "response_mode": "json",
    "result_contract": {
      "kind": "async_job",
      "required_response_fields": ["job_id", "status_url", "message"],
      "next_poll_url_field": "status_url",
      "terminal_signal": "jobstatus.status in terminal_*_statuses",
      "status_field": "status",
      "non_terminal_statuses": ["queued", "started", "deferred", "scheduled"],
      "terminal_success_statuses": ["finished"],
      "terminal_failure_statuses": ["failed", "stopped", "canceled"],
      "suggested_poll_interval_seconds": 5,
      "progress_field": "progress"
    },
    "estimated_duration": {
      "bucket": "slow",
      "typical_seconds": 900
    },
    "batch_mode_behavior": "supports_batch_parent",
    "base_project_behavior": "allowed",
    "mutates_controllers": ["wepp", "soils"],
    "invalidates_steps": ["run-wepp-watershed"]
  },
  "schema_version": 1,
  "request": {
    "type": "object",
    "properties": {
      "clip_soils": {
        "type": "boolean",
        "constraint_mode": "static",
        "source_controller": "soils"
      },
      "clip_soils_depth": {
        "type": "number",
        "minimum": 0.0,
        "constraint_mode": "static",
        "source_controller": "soils"
      },
      "channel_critical_shear": {
        "type": "number",
        "minimum": 0.0,
        "constraint_mode": "run_resolved",
        "constraint_source": "controller_state",
        "source_controller": "wepp"
      },
      "sol_ver": {
        "type": "string",
        "source_controller": "soils",
        "constraint_mode": "run_resolved",
        "constraint_source": "controller_state",
        "enum_available": ["v2006", "v2018"],
        "enum_labels": {
          "v2006": "Legacy disturbed soil defaults",
          "v2018": "Updated disturbed soil defaults"
        },
        "available_if": {
          "field": "context.active_mods",
          "op": "contains",
          "value": "disturbed"
        },
        "required_if": {
          "field": "context.active_mods",
          "op": "contains",
          "value": "disturbed"
        }
      },
      "expected_run_state_revision": {
        "type": "string",
        "description": "Optimistic concurrency precondition when using body mode."
      }
    }
  },
  "responses": {
    "success": {
      "required": ["job_id", "status_url", "message"],
      "example": {
        "job_id": "rq-551",
        "status_url": "/rq-engine/api/jobstatus/rq-551",
        "message": "Job enqueued."
      }
    },
    "conflict": {
      "status_code": 409,
      "error_code": "stale_run_state"
    }
  }
}
```

For upload operations, request schemas SHOULD express conditional rules via
`available_if` and `required_if` predicates on relevant fields.
Upload `file_fields` metadata SHOULD include executable format constraints
(`allowed_extensions`, media types, max size, CRS, extent, resolution, and
value semantics where classification rasters are expected).

## Conditional Constraint Predicate Grammar

- `required_if` and `available_if` predicates MUST use this JSON grammar:
  - leaf predicate:
    - `field`: request field path or context path (for example
      `context.active_mods`)
    - `op`: one of `eq`, `ne`, `in`, `not_in`, `contains`, `gte`, `lte`,
      `exists`
    - `value`: scalar or array for the operator
  - composite predicate:
    - `all`: array of predicates (logical AND)
    - `any`: array of predicates (logical OR)
    - `not`: single predicate
- Unknown operators MUST be rejected as schema errors.
- Context paths MUST be documented by schema payloads (for example
  `context.active_mods`, `context.region`).

## Config Catalog Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "configs": [
    {
      "config_id": "disturbed9002_wbt",
      "display_name": "Disturbed Watershed (WBT)",
      "active_mods": ["disturbed", "wepp"],
      "supported_regions": ["conus"],
      "required_upload_steps": ["upload-sbs"],
      "recommended_for": ["post_fire", "debris_flow_ready"]
    },
    {
      "config_id": "lt_default_wbt",
      "display_name": "Long-Term Watershed (WBT)",
      "active_mods": ["wepp"],
      "supported_regions": ["conus", "europe"],
      "required_upload_steps": [],
      "recommended_for": ["baseline_watershed"]
    }
  ]
}
```

## Geospatial Metadata Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "runid": "abc123",
  "config": "disturbed9002_wbt",
  "region": "conus",
  "dem_coverage": {
    "supported": true,
    "source": "3dep",
    "extent_bbox": [-117.34, 45.48, -116.91, 45.81]
  },
  "recommended_defaults": {
    "map_center": [-117.11, 45.64],
    "map_bounds": [-117.34, 45.48, -116.91, 45.81],
    "map_zoom": 11,
    "map_zoom_resolution_m_per_px": 9.6,
    "csa": 10.0,
    "mcl": 45.0
  },
  "dynamic_constraints": {
    "climate_mode": {
      "enum_available": [0, 5, 6, 11]
    },
    "soils_mode": {
      "enum_available": ["ssurgo"]
    },
    "sol_ver": {
      "enum_available": ["v2006", "v2018"]
    }
  },
  "field_availability": {
    "map_center": {
      "state": "available"
    },
    "csa": {
      "state": "available"
    },
    "station_catalog": {
      "state": "pending",
      "reason_code": "awaiting_dem_fetch"
    }
  },
  "computed_at": "2026-04-10T10:22:31Z"
}
```

### Batched Operation Docs Snapshot (Optional)

- `GET /api/runs/{runid}/{config}/endpoints` accepts optional query param
  `include_operation_docs=true`.
- When enabled, payload includes `operation_docs` keyed by `operation_id`, with:
  - `operation_descriptor`
  - `request` + `responses` + `schema_version`
  - `resolved_defaults` + `defaults_context` + `computed_at`
  - `errors`
- This batched snapshot is intended to reduce per-operation discovery chatter
  for discovery-first operator/agent loops.

```json
{
  "operations": [
    {"operation_id": "rq_engine_build_climate"}
  ],
  "operation_docs": {
    "rq_engine_build_climate": {
      "schema_version": 1,
      "request": {"type": "object"},
      "responses": {"success": {"required": ["job_id"]}},
      "resolved_defaults": {
        "climate_mode": 11,
        "observed_start_year": 1990,
        "observed_end_year": 2020
      },
      "defaults_context": {
        "config": "disturbed9002_wbt",
        "active_mods": ["disturbed", "wepp"],
        "region": "conus"
      },
      "computed_at": "2026-04-11T15:35:10Z",
      "errors": [
        {"error_code": "validation_error"}
      ]
    }
  }
}
```

## Operation Error Catalog Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "operation_id": "rq_engine_build_climate",
  "errors": [
    {
      "error_code": "missing_station_selection",
      "recoverable": true,
      "http_statuses": [400, 409],
      "recovery_actions": [
        {
          "operation_id": "rq_engine_build_climate",
          "required_fields": ["climatestation"]
        }
      ]
    },
    {
      "error_code": "climate_mode_unavailable_for_region",
      "recoverable": true,
      "http_statuses": [400],
      "recovery_actions": [
        {
          "operation_id": "rq_engine_build_climate",
          "required_fields": ["climate_mode"]
        }
      ]
    }
  ]
}
```

## Mutation Write Preconditions (Optimistic Concurrency)

- Run-scoped mutating operations that can change run/controller state MUST enforce
  `write_precondition` when `write_precondition.required=true`.
- Clients MUST satisfy the precondition by providing one of:
  - `X-Run-State-Match: <run_state_revision>` header (`x_run_state_match`
    mode), or
  - `expected_run_state_revision` request field (`expected_run_state_revision`
    mode).
- `If-Match` is reserved for standard HTTP entity-tag semantics and MUST NOT be
  overloaded with `run_state_revision`.
- If the provided precondition does not match current state, the server MUST
  reject the mutation with HTTP `409` and canonical error payload:

```json
{
  "error": {
    "message": "Run state changed since last read.",
    "code": "stale_run_state",
    "details": "expected=runstate:abc123:481 current=runstate:abc123:489"
  },
  "current_run_state_revision": "runstate:abc123:489"
}
```

## Idempotency And Retry Contract

- Mutating operations MUST declare `idempotency_policy` in their descriptors.
- When `idempotency_policy.supported=true`:
  - clients SHOULD send an idempotency key at one of `key_locations`;
  - when `replay_behavior=return_original_success`, replay with the same key and
    equivalent payload MUST return the original success contract (same canonical
    result shape);
  - when `replay_behavior=reject_duplicate`, replay with the same key and
    equivalent payload MUST return `duplicate_replay_status_code` with
    `duplicate_replay_error_code`;
  - replay with the same key and non-equivalent payload MUST return
    `mismatch_status_code` with `mismatch_error_code`.
- When `idempotency_policy.supported=false`:
  - clients MUST treat transport-level retries as potentially non-idempotent and
    re-read `pipeline`/`readiness` before retrying.

Project-config update apply has an additional preview-bound retry rule. Only
the latest amendment's same non-null `preview_id` with matching current/result
digest returns idempotent success; it returns HTTP 200 without enqueue. A
different/null/non-latest ID is stale, and a matching ID with digest mismatch
is diagnostically unavailable. Descriptors MUST advertise both the ordinary
HTTP 202 `job_id` result and the exact HTTP 200 recovered-result shape.

## Operation Defaults Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "operation_id": "rq_engine_build_climate",
  "resolved_defaults": {
    "climate_mode": 11,
    "observed_start_year": 1990,
    "observed_end_year": 2020
  },
  "defaults_context": {
    "config": "disturbed9002_wbt",
    "active_mods": ["disturbed", "wepp"],
    "region": "conus"
  },
  "computed_at": "2026-04-10T10:22:31Z"
}
```

## Pipeline Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "updated_at": "2026-04-10T10:22:31Z",
  "etag": "W/\"pipeline:abc123:481\"",
  "runid": "abc123",
  "config": "disturbed9002_wbt",
  "active_mods": ["disturbed", "wepp"],
  "recent_invalidations": [
    {
      "source_operation_id": "rq_engine_upload_sbs",
      "at": "2026-04-10T09:17:11Z",
      "invalidated_steps": ["build-soils", "build-landuse", "run-wepp", "run-wepp-watershed"]
    }
  ],
  "steps": [
    {
      "step_id": "fetch-dem-and-build-channels",
      "operation_id": "rq_engine_fetch_dem_and_build_channels",
      "status": "completed",
      "execution_mode": "async",
      "preconditions_met": true,
      "depends_on": [],
      "blocks": ["set-outlet"],
      "can_run_now": false,
      "allow_rerun": true,
      "parallel_group": "watershed_foundation",
      "endpoint": "/api/runs/{runid}/{config}/fetch-dem-and-build-channels",
      "method": "POST",
      "returns_job": true,
      "success_status_codes": [200],
      "estimated_duration_bucket": "slow",
      "estimated_duration_seconds": 180,
      "suggested_poll_interval_seconds": 5,
      "produces": [
        {
          "type": "controller_state",
          "target": "watershed.has_channels"
        }
      ],
      "last_attempt": {
        "job_id": "rq-111",
        "outcome": "finished",
        "ended_at": "2026-04-10T09:02:14Z",
        "error_code": null,
        "error_message": null,
        "recoverable": null,
        "recovery_hint": null
      }
    },
    {
      "step_id": "upload-sbs",
      "operation_id": "rq_engine_upload_sbs",
      "status": "completed",
      "execution_mode": "sync",
      "preconditions_met": true,
      "depends_on": ["build-subcatchments-and-abstract-watershed"],
      "blocks": ["build-soils"],
      "can_run_now": false,
      "allow_rerun": true,
      "parallel_group": null,
      "endpoint": "/api/runs/{runid}/{config}/tasks/upload-sbs/",
      "method": "POST",
      "returns_job": false,
      "success_status_codes": [200],
      "estimated_duration_bucket": "fast",
      "estimated_duration_seconds": 8,
      "request_content_type": "multipart/form-data",
      "required_fields": ["input_upload_sbs"],
      "produces": [
        {
          "type": "controller_state",
          "target": "mods.disturbed.sbs_uploaded"
        }
      ],
      "last_attempt": {
        "outcome": "finished",
        "ended_at": "2026-04-10T09:17:11Z",
        "error_code": null,
        "error_message": null,
        "recoverable": null,
        "recovery_hint": null
      }
    },
    {
      "step_id": "build-climate",
      "operation_id": "rq_engine_build_climate",
      "status": "running",
      "execution_mode": "async",
      "preconditions_met": true,
      "depends_on": ["build-subcatchments-and-abstract-watershed"],
      "blocks": ["run-wepp"],
      "can_run_now": false,
      "allow_rerun": true,
      "parallel_group": "prep_after_abstraction",
      "endpoint": "/api/runs/{runid}/{config}/build-climate",
      "method": "POST",
      "returns_job": true,
      "success_status_codes": [200],
      "estimated_duration_bucket": "medium",
      "estimated_duration_seconds": 120,
      "suggested_poll_interval_seconds": 5,
      "active_job_id": "rq-223",
      "progress": {
        "completed": 6,
        "total": 12,
        "unit": "subcatchments",
        "percent": 50.0,
        "updated_at": "2026-04-10T10:22:30Z"
      },
      "produces": [
        {
          "type": "controller_state",
          "target": "climate.built"
        }
      ],
      "last_attempt": {
        "job_id": "rq-222",
        "outcome": "failed",
        "ended_at": "2026-04-10T09:21:49Z",
        "error_code": "missing_station_selection",
        "error_message": "Missing station selection for selected climate mode.",
        "recoverable": true,
        "recovery_hint": "Set climatestation or switch to a compatible climate_mode."
      }
    }
  ]
}
```

## Readiness Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "updated_at": "2026-04-10T10:22:31Z",
  "etag": "W/\"readiness:abc123:481\"",
  "run": {
    "has_dem": true,
    "mods": ["disturbed", "wepp"]
  },
  "watershed": {
    "channels_built": true,
    "outlet_set": true,
    "abstracted": true,
    "num_subcatchments": 42
  },
  "climate": {
    "built": false,
    "mode": null
  },
  "landuse": {
    "built": true,
    "mode": "nlcd"
  },
  "soils": {
    "built": true,
    "mode": "ssurgo"
  },
  "wepp": {
    "hillslopes_run": false,
    "watershed_run": false
  },
  "mods": {
    "disturbed": {
      "enabled": true,
      "sbs_uploaded": true,
      "sol_ver_selected": true
    },
    "features_export": {
      "enabled": false
    }
  },
  "invalidated_steps": [
    {
      "step_id": "build-soils",
      "operation_id": "rq_engine_build_soils",
      "source_operation_id": "rq_engine_upload_sbs",
      "invalidated_at": "2026-04-10T09:17:11Z"
    },
    {
      "step_id": "run-wepp",
      "operation_id": "rq_engine_run_wepp",
      "source_operation_id": "rq_engine_upload_sbs",
      "invalidated_at": "2026-04-10T09:17:11Z"
    }
  ],
  "blocking_issues": [
    {
      "issue_id": "issue_climate_station_missing",
      "code": "climate_station_missing",
      "message": "No climate station selected for the active climate mode.",
      "severity": "error",
      "controller": "climate",
      "field": "climatestation",
      "operation_id": "rq_engine_build_climate",
      "recoverable": true,
      "recovery_hint": "Set climatestation or choose a compatible climate_mode.",
      "recovery_actions": [
        {
          "operation_id": "rq_engine_build_climate",
          "required_fields": ["climatestation"],
          "priority": 1
        },
        {
          "operation_id": "rq_engine_build_climate",
          "required_fields": ["climate_mode"],
          "priority": 2
        }
      ]
    }
  ],
  "ready_operations": [
    {
      "operation_id": "rq_engine_build_soils",
      "step_id": "build-soils",
      "reason": "dependencies_satisfied"
    }
  ],
  "ineligible_operations": [
    {
      "operation_id": "rq_engine_run_wepp",
      "step_id": "run-wepp",
      "blocked_by_issue_ids": ["issue_climate_station_missing"]
    }
  ],
  "next_actionable_steps": [
    {
      "step_id": "build-climate",
      "operation_id": "rq_engine_build_climate",
      "priority": 1,
      "reason": "last_blocking_gap_before_run_wepp",
      "related_issue_ids": ["issue_climate_station_missing"]
    },
    {
      "step_id": "build-soils",
      "operation_id": "rq_engine_build_soils",
      "priority": 2,
      "reason": "invalidated_by_recent_mutation",
      "invalidated_by_operation_id": "rq_engine_upload_sbs"
    }
  ]
}
```

## Outputs Payload

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "updated_at": "2026-04-10T10:22:31Z",
  "etag": "W/\"outputs:abc123:481\"",
  "artifacts": [
    {
      "id": "features_export_latest",
      "kind": "zip",
      "producer_operation_id": "rq_engine_export_features_submit",
      "producer_step_id": "export-features",
      "producer_job_id": "rq-998",
      "produced_at": "2026-04-10T10:20:02Z",
      "source_run_state_revision": "runstate:abc123:479",
      "expires_at": "2026-04-17T10:20:02Z",
      "content_type": "application/zip",
      "size_bytes": 1834247,
      "sha256": "9c6c8f2de1d0fa4b92d3fa2f60f5f376fa2b36286f7496cff57d4c4555d52d7e",
      "result_source": "jobinfo.result",
      "download_url": "/rq-engine/api/runs/abc123/disturbed9002_wbt/export/features/job/rq-998/download",
      "download_url_params": {
        "runid": "abc123",
        "config": "disturbed9002_wbt",
        "job_id": "rq-998"
      },
      "download_url_template": "/rq-engine/api/runs/{runid}/{config}/export/features/job/{job_id}/download"
    }
  ],
  "exports": [
    {
      "operation_id": "rq_engine_export_geopackage",
      "path": "/api/runs/{runid}/{config}/export/geopackage",
      "response_mode": "file"
    }
  ]
}
```

## Output/Result Discovery Rules
- Pipeline `produces` entries declare post-success state/artifact expectations.
- `outputs` endpoint SHOULD provide the normalized artifact/export index for
  agents that do not want to infer outputs from controller state.
- Artifact entries MUST include concrete retrieval handles (`download_url`,
  `producer_job_id`) when immediately fetchable.
- Downloadable artifact entries MUST include trust/provenance metadata:
  - `produced_at`
  - `source_run_state_revision`
  - `expires_at` (or explicit `null` when non-expiring)
  - `content_type`
  - `size_bytes`
  - `sha256`
- If templated retrieval paths are emitted, artifact entries SHOULD include
  concrete substitution values (`download_url_params`) so clients do not infer
  placeholder bindings.
- `result_source` indicates where a caller should read success artifacts:
  - `controller_state`
  - `jobinfo.result`
  - direct export endpoint response

## Hints And Templates
- Hints payload remains optional UI/agent metadata for labels, grouping, and conditional enablement.
- Templates payload SHOULD include both:
  - static named templates (for reusable profiles),
  - run-resolved defaults (context-aware values).
- Template entries SHOULD be fully machine-actionable and include:
  - applicability (`configs`, `active_mods`, `regions`)
  - `parameters` (complete request payload, not only overrides)
  - `sufficient_without_overrides` (whether direct execution is safe)
  - optional `missing_required_fields` when further input is needed.

```json
{
  "contract_version": "1.0.0-draft",
  "deployment_revision": "2026-04-10.1",
  "run_state_revision": "runstate:abc123:481",
  "controller": "climate",
  "templates": [
    {
      "template_id": "disturbed_conus_default",
      "display_name": "Disturbed CONUS Default",
      "applicability": {
        "configs": ["disturbed9002_wbt"],
        "active_mods": ["disturbed", "wepp"],
        "regions": ["conus"]
      },
      "parameters": {
        "climate_mode": 11,
        "observed_start_year": 1990,
        "observed_end_year": 2020
      },
      "sufficient_without_overrides": true
    },
    {
      "template_id": "observed_station_required",
      "display_name": "Observed Station Climate",
      "applicability": {
        "configs": ["disturbed9002_wbt", "lt_default_wbt"],
        "active_mods": ["wepp"],
        "regions": ["conus"]
      },
      "parameters": {
        "climate_mode": 2,
        "observed_start_year": 1990,
        "observed_end_year": 2020
      },
      "sufficient_without_overrides": false,
      "missing_required_fields": ["climatestation"]
    }
  ],
  "run_resolved_defaults": {
    "climate_mode": 11
  }
}
```

## Project Config Locale and Capability Authority

For the landuse, soil, and climate operations changed by WP12D, controller
schemas, endpoint schemas/defaults/errors, list-endpoint operation documents,
pipeline, and readiness MUST derive choices from the same resolved run
authority that paired mutations/builds enforce.

Authority classification occurs before discovery:

- complete flattened schema-v2/schema-v3 uses validated stored authority;
- projection-eligible flattened schema-v1 named presets with an exact config
  digest, active filename/parent-chain-congruent identity and current source
  hashes, byte-exact canonical rematerialization, and one congruent recognized
  Builder base without locale overlay use current locale authority for only
  climate and land cover;
- flattened no-capability and other schema-v1 states retain established
  compatibility without live registry consultation;
- non-flattened effective locale `us`, `eu`, `canada`, `au`, or `earth` uses
  the matching current Builder graph; and
- non-Builder, overlay, Turkey, and RHEM retain localized catalogs.

The exact climate axes are US Vanilla/PRISM/Daymet/gridMET/DEP NEXRAD/Future
CMIP5/User-Defined, Europe exactly Vanilla/E-OBS Modified/User-Defined, Canada
Vanilla/Daymet/User-Defined, Australia Vanilla/AGDC/User-Defined, and Earth
Vanilla/User-Defined. A Builder Land-cover selection sets the project default;
it MUST NOT narrow discovery or mutation below the complete locale envelope.

Discovery MUST NOT advertise a stable/runtime value that mutation rejects. A
different unsupported selection fails before NoDb mutation, timestamp removal,
file write, or enqueue. One persisted outside-authority current value may be
described as disabled exact-current and rebuilt unchanged.

User-Defined Climate upload is not an unchanged rebuild. When graph authority
exists, `upload-cli` MUST require `user_defined_cli` in the resolved climate
axis before multipart read/save, timestamp removal, reservation, or enqueue;
outside-authority current state does not authorize replacement content. A no-
graph compatibility state retains established upload behavior.

Invalid non-flattened locale advertises/returns `409 locale_authority_invalid`.
A required unavailable Builder registry advertises/returns `503
builder_registry_error` with `Retry-After: 5`. Both use canonical diagnostic
`details` and `error_id`, and auth/run-access errors retain precedence.

Project-config update availability is read-only and returns nullable
`update_kind`, `acknowledgment_required`, `current_digest`, and nullable
`last_update`; it never includes the graph delta. Preview returns complete
additions, deterministic resulting digest, and nullable capability-refresh
detail. Apply request shape follows the preview: `preview_id` always, trigger
only for additions, and exact versioned acknowledgment only for a capability
delta. Missing acknowledgment returns `400
capability_refresh_acknowledgment_required`; drift returns `409
stale_config_preview` before reservation.

When non-null, `capability_refresh` MUST use the exact project-owned config
contract section 13.1 schema: locale/profile tokens, preserved selections,
acknowledgment, prior/resulting graph/structure/provider/binary/parent-chain
identities, and typed sorted changes with null-preserving before/after and
support-state metadata. Endpoint schemas/defaults/errors, operation documents,
pipeline/readiness descriptors, and runtime payloads MUST preserve those exact
required members, types, nulls, and deterministic ordering; an untyped object
placeholder is insufficient.

`last_update` is null or `{sequence, kind, preview_id, prior_sha256,
resulting_sha256}` with historical missing kind/preview inferred as
`additive`/JSON `null`. Terminal job failure is reconciled against these fields
as not applied, committed/recovered, or explicitly indeterminate.

## Caching And Conditional Requests
- Endpoints SHOULD return `ETag`.
- Clients MAY use `If-None-Match`.
- Servers SHOULD return `304` when payloads are unchanged.
- For snapshot reads, unchanged payload means `etag`, `run_state_revision`, and
  `updated_at` remain stable for the same domain snapshot.

## Cross-Endpoint Consistency

Future MACA climate submissions may include `maca_projection` under the
[MACA selection contract](maca-cmip5-selection-contract.md). Omission preserves
the saved choice (legacy absence resolves to GFDL-ESM2G/RCP8.5); invalid explicit
values produce the existing validation envelope with field `maca_projection`
and code `invalid_maca_selection`. Dataset/mode authority and queue wiring are
unchanged. Conformance is covered by climate parser persistence/rollback tests
and RQ field-error/no-enqueue tests.
- All endpoints in this contract MUST emit the same `deployment_revision` for
  a stable deployment/configuration snapshot.
- Run-scoped endpoints in this contract MUST emit:
  - `run_state_domain`
  - domain-correct `run_state_revision`
  - `run_state_vector`
- For stable run snapshots, `run_state_vector` values MUST be internally
  consistent and monotonic per domain.
- Agents performing multi-call planning SHOULD treat either
  `deployment_revision` changes or relevant `run_state_vector` domain changes as
  stale-read boundaries and re-fetch planning surfaces (`pipeline`,
  `readiness`, `outputs`, and operation defaults) before enqueueing the next
  step.
- Historical note: the baseline revision-domain gap observed on 2026-04-11
  (orchestration vs metadata ambiguity) was closed in
  `20260411_rq_operator_experience_hardening` by shipping explicit
  `run_state_domain` and phased `run_state_vector` payload semantics.

## Compatibility Rules
- Additive fields are allowed in payloads.
- Breaking schema behavior (type changes, field removals, enum narrowing) MUST increment `schema_version`.
- New controllers and steps MAY be added without version changes.

## Security Rules
- Responses MUST NOT include secrets, bearer tokens, CSRF tokens, or internal filesystem paths.
- Responses SHOULD avoid direct PII. If identity context is needed for hints/defaults, use role/capability booleans.

## Suggested Rollout Order
1. Setup bootstrap discovery: `/api/configs`, setup endpoint catalog/schema/defaults. (Implemented in package `20260410_rq_controller_state_setup_discovery`.)
2. `pipeline` and `readiness` endpoints (orchestration substrate).
3. Endpoint-level schemas/defaults for `build-climate`, `build-landuse`, `build-soils`, `run-wepp`.
4. Upload operation metadata hardening (`upload-dem`, `upload-cli`, `upload-sbs`, `upload-cover-transform`).
5. Controller surfaces for `watershed`, `climate`, `landuse`, `soils`, `wepp`.
6. Operation error taxonomy (`.../endpoints/{operation_id}/errors`).
7. Optional/peripheral controllers (`roads`, `path_ce`, `features_export`).

## ExecPlan Work-Package Roadmap

Implementation of this contract SHOULD be executed as a sequenced set of
work-packages under `docs/work-packages/` (see `docs/work-packages/README.md`).
Each open/in-progress package MUST include:
- `package.md`
- `tracker.md`
- active ExecPlan at `prompts/active/<slug>_execplan.md`
When a package is closed, its active ExecPlan SHOULD be archived to
`prompts/completed/` with an outcome note.

| Order | Proposed Work-Package Folder | Primary Scope | Exit Criteria | Depends On | Progress State |
|---|---|---|---|---|---|
| 1 | `20260410_rq_controller_state_foundation` | Freeze contract join keys and descriptor invariants (`operation_id`, `step_id`, descriptor required fields), plus OpenAPI alignment plan. | Contract sections stabilized; unresolved schema ambiguities closed; implementation checklist accepted. | none | Complete |
| 2 | `20260410_rq_controller_state_setup_discovery` | Implement non-run-scoped setup surfaces: `/api/configs`, `/api/configs/{config}`, `/api/endpoints`, setup schema/defaults/errors endpoints. | Agent can discover valid configs and call `create` without out-of-band docs; setup discovery tests pass. | 1 | Complete |
| 3 | `20260410_rq_controller_state_orchestration_reads` | Implement run-scoped orchestration reads: `/pipeline`, `/readiness`, step state machine fields, invalidation lineage, next-action semantics. | Deterministic readiness->next_actionable_steps loop verified for baseline and disturbed configs. | 1, 2 | Complete |
| 4 | `20260410_rq_controller_state_schema_defaults` | Implement controller and endpoint schema/default surfaces with `constraint_mode`, predicate grammar, and run-resolved defaults. | Schema/default endpoints provide machine-checkable constraints for core build/run operations. | 1, 3 | Complete |
| 5 | `20260410_rq_controller_state_geospatial_uploads` | Implement `/geospatial-metadata` and upload metadata contracts (format/CRS/extent/resolution/value semantics). | Agent can resolve first-step geospatial defaults and validate upload payloads pre-submit. | 2, 4 | Complete |
| 6 | `20260410_rq_controller_state_errors_progress_outputs` | Implement operation error catalogs, async progress signals, and `/outputs` artifact index with trust/provenance metadata. | Agent can recover from cataloged errors, poll with progress, and fetch artifacts from `outputs` only. | 3, 4, 5 | Complete |
| 7 | `20260410_rq_controller_state_auth_concurrency` | Enforce/auth-rollout for `rq:read` aliasing, accepted-auth metadata parity, optimistic concurrency, and idempotency behavior. | Mutation/read preconditions and auth modes match descriptor metadata in tests. | 2, 3, 4, 6 | Complete |
| 8 | `20260410_rq_controller_state_contract_cutover` | Contract freeze and cutover: update inventory/checklist artifacts, OpenAPI contract tests, docs pointers, and rollout notes. | All new endpoints present in frozen inventory/checklist; contract tests green; legacy doc pointers rehomed; package 1-7 gate evidence includes command outcomes; accepted auth least-privilege bridge (`rq:status` -> minted broader session scopes) has explicit cutover decision; row 6-7 watch-list items dispositioned (resolved or explicitly accepted). | 2, 3, 4, 5, 6, 7 | Complete |
| 9 | `20260411_rq_operator_experience_hardening` | Harden operator experience end-to-end: machine-safe token bootstrap (no `wctl` dependency), run-state revision coherence metadata (`run_state_domain`/`run_state_vector`), strict freshness semantics (`updated_at`, `data_state`, `data_updated_at`), and smoke-runbook reliability rules. | API operators can execute auth bootstrap + controller-state smoke entirely via HTTP clients; revision/freshness fields are deterministic and contract-guarded; smoke runbook gating no longer depends on hard-coded pass counts. | 8 | Complete |

### Row 8 Cutover Dispositions (2026-04-10)

- Auth least-privilege bridge (`rq:status` bearer requirement on
  `/session-token` mint with broader minted session scopes) is accepted as a
  compatibility residual/design risk for the current frozen baseline.
  Any policy change requires synchronized route, descriptor, and contract
  updates in a follow-on package.
  Owner: rq-engine API contract maintainers.
- Row-6 watch-list item: `source_run_state_revision` provenance sentinel is
  explicitly accepted as `"unknown"` when upstream export metadata does not yet
  persist source run revision. This remains deterministic and contract-visible
  until provenance persistence is implemented.
  Owner: outputs/export contract maintainers.
- Row-6 watch-list item: open polling visibility policy remains unchanged at
  cutover (`RQ_ENGINE_POLL_AUTH_MODE=open` default with optional token modes,
  rate limiting, and audit logging). No additional open-read surfaces were
  introduced; policy changes require a separate scoped package.
  Owner: rq-engine auth/polling maintainers.

- Progress state vocabulary for this roadmap:
  - `Planned`
  - `In Progress`
  - `Blocked`
  - `Complete`

- `Depends On` values in this table MUST be explicit comma-separated order
  numbers (for example `2, 3, 4`), not numeric ranges.

- For each package, update:
  - `docs/work-packages/<package>/tracker.md`
  - `PROJECT_TRACKER.md`
  - `docs/work-packages/20260208_rq_engine_agent_usability/artifacts/*` when
    endpoint inventory/contract coverage changes.
- Recommended verification gates per package:
  - `wctl run-pytest tests/microservices/test_rq_engine_openapi_contract.py`
  - focused rq-engine route tests touched by the package
  - `wctl doc-lint --path docs/schemas/rq-controller-state-contract.md`
    (and related schema docs when changed)
  - end-to-end smoke runbook:
    `docs/work-packages/20260410_rq_controller_state_contract_cutover/artifacts/2026-04-11_rq_controller_state_e2e_smoke_runbook.md`

## Supported End-to-End Workflows
1. Existing run re-run (`runid/config` already exists).
2. Create/fork plus upload inputs, bootstrapped from non-run-scoped
   `/api/configs` and `/api/endpoints` discovery then continued via run-scoped
   discovery once a `runid/config` is known.
3. Prep/build/run orchestration through pipeline/readiness.
4. Export/download output discovery via `outputs` and export operations.

## Change Management
- As this draft is implemented package-by-package:
  - add endpoints to `docs/schemas/rq-engine-endpoint-inventory.md`
  - add route rows to `docs/work-packages/20260208_rq_engine_agent_usability/artifacts/route_contract_checklist_20260208.md`
  - update `docs/schemas/rq-engine-agent-api-contract.md`
  - add OpenAPI/contract tests in `tests/microservices/`

## Gridded ESDAC soil build inputs

The Soils panel and build admission share the effective ESDAC source selection. The editor is available before the first build. Profile settings are bound to their admitted job, including retries. The Soils summary shows a persistent warning above coverage when the accepted release used subsoil defaults. Its count describes the actual artifacts consumed by downstream stages. A later failed attempt can show its diagnostics without relabeling those artifacts. [ESDAC source and job input contract](esdac-soil-source-contract.md#project-defaults-for-a-missing-subsoil-material)

## Climate operation selection on reload

The Climate panel follows the most recent
verified build or CLI upload using the existing two RedisPrep references. It
reads RQ records without creating a new receipt or writing run state. For a
single recorded operation, verify the RQ job's expected function and run before
following it. For two recorded operations, require two distinct verified jobs
and select by strictly ordered RQ creation times. If either record expires,
association cannot be verified, creation times tie, or the RQ lookup is unavailable,
show that job details are unavailable. Do not restore a surviving older failure
in that situation. An RQ poll that reports the selected job missing uses the
same neutral status.

An accepted browser submission selects its returned job ID. Rejected requests
do not select an ID. Once a job is selected, obsolete tagged messages must not
change its status, details, or report. Untagged informational messages may still
be displayed. Keep the current rendered filename and report during submission
and while the replacement is pending. Refresh them from the report returned
after the selected job completes. Discard report responses that are older than a
newer summary request. On reload, request the current climate summary
independently under its existing climate availability check. This status protocol does not
provide durable climate publication or rollback. The orchestration endpoint's
explicit build-climate step continues to track the build operation itself.

## Uploaded landuse attempts

Landuse Options displays the incompatible source/map error from the build response and keeps the last
usable report accessible during rejection and pending work. Display the
tracked job only for accepted asynchronous work. A rejected or unaccepted
attempt does not replace the report or indicate that a build completed.
Batch input configuration without delineation returns a settings-only
acknowledgement, which Landuse Options shows in its status area. An older
submission rejection cannot replace a newer submission's feedback. Apply the [European land cover and mapping contract](european-landuse-mapping-contract.md#uploaded-raster-compatibility).

## User-defined Multiple climate upload reference

The optional multipart `multiple_scaling_reference_location` enum is bound to the accepted upload attempt. The [Multiple Scaling Reference Location contract](climate-precipitation-scaling-contract.md#multiple-scaling-reference-location) governs missing values, eligibility, validation, worker publication and reload. Existing project capability and run authorization checks precede applying the selection.
