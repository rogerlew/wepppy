# RQ Engine Agents Guide

## Authorship
**This document and all AGENTS.md documents are maintained by GitHub Copilot / Codex which retain full authorship rights for all AGENTS.md content revisions. Agents can author AGENTS.md document when and where they see fit.**

## Purpose
`wepppy.microservices.rq_engine` is the FastAPI surface that enqueues RQ jobs for
WEPPcloud run workflows and exposes job polling endpoints. Agents should treat
this service as the canonical async interface for run-scoped operations.

## Contract Authority (Required)
- Follow `docs/standards/contract-first-change-standard.md`, including its finite
  canonical-authority set, conflict handling, and ancestor-checkpoint gate.
- Applicable current canonical domain and shared/cross-cutting contracts are
  normative. Routes, workers, and tests demonstrate conformance; they do not
  silently redefine the contract. Historical and archived plans are context
  only, never amendment targets.
- Before changing intended payload keys/types/defaults/aliases, authorization,
  enqueue/dependency behavior, or completion/error semantics, amend every
  applicable contract in the accepted checkpoint revision. Only then change the
  route, worker, and tests together.
- If implementation contradicts a contract, treat that as a defect. Restore
  conformance, or obtain operator approval and amend every applicable contract
  before editing code. If applicable contracts conflict, stop and ratify the
  resolution before implementation.
- If no domain contract exists, create or ratify it through the registered
  contract package before introducing new UI-coupled RQ behavior.

## Entrypoint
- `wepppy/microservices/rq_engine/__init__.py` defines the FastAPI `app`,
  installs the auth-actor hook, and registers every router under `/api`.
- `/health` returns `{status: ok, scope: rq-engine}`.
- Reverse proxies can set `X-Forwarded-Prefix`; the middleware maps that to
  `root_path`.

## Agent Workflow (Recommended)
1. **Issue a session token**: `POST /api/runs/{runid}/{config}/session-token`.
   - Accepts a session cookie or a bearer token with `rq:status` scope.
   - Returns a short-lived bearer token with `rq:enqueue`, `rq:status`, and
     `rq:export` scopes plus `runid`/`config` claims.
2. **Enqueue work** with `Authorization: Bearer <token>` using the run-scoped
   routes (climate, watershed, wepp, landuse, soils, etc.).
3. **Poll jobs**: `GET /api/jobstatus/{job_id}` or `GET /api/jobinfo/{job_id}`.
4. **Cancel jobs**: `POST /api/canceljob/{job_id}` (requires `rq:status` or `culvert:batch:submit`).

## Auth and Access Control
- `auth.py` validates JWTs and supports token classes: `user`, `session`,
  `service`, `mcp`.
- Run-scoped endpoints must call `authorize_run_access(claims, runid)`.
  - `user` tokens are checked against run owners or public runs.
  - `session` tokens are validated via Redis DB 11
    `auth:session:run:{runid}:{session_id}` markers.
  - `service`/`mcp` tokens must include the run id in `runs`/`runid` claims.
- Cookie-backed session-token issuance resolves Admin/Root roles from the
  current user record; optional role fields cached in the Flask session are not
  authorization authority.
- Admin-only endpoints use `require_roles(..., ["Admin"])`. Run Sync requires both roles via `require_roles(..., ["Admin", "Root"])`.
- `require_jwt()` sets the auth actor; `install_rq_auth_actor_hook()` writes that
  payload into `job.meta["auth_actor"]` for auditing.

## Dev-Agent Auth Workflow (Local/Shared Dev)
- Canonical credential playbook:
  - `wepppy/weppcloud/static-src/tests/smoke/AGENTS.md`
- Preferred local secret file:
  - `docker/secrets/dev-agent.env` (gitignored, mode `0600`)
- Expected account:
  - `dev-agent@example.com` with roles `User`, `Admin`, `Root`, `PowerUser`
- Fast path to test rq-engine from a browser-backed session:
  1. Sign in at `/weppcloud/login` as `dev-agent`.
  2. Mint bearer token via `POST /weppcloud/profile/mint-token` (requires CSRF header).
  3. Call rq-engine with `Authorization: Bearer <token>`.
- Admin route sanity checks (role + scope coverage):
  - `GET /rq-engine/api/admin/recently-completed-jobs`
  - `GET /rq-engine/api/admin/jobs-detail`

## Response Contract (Must)
- Follow `docs/schemas/rq-response-contract.md`.
- Use canonical keys (`job_id`, `job_ids`, `message`, `warnings`, `result`).
- Error payloads must be:
  ```json
  {"error": {"message": "...", "code": "optional", "details": "..."}}
  ```
- Prefer helpers in `responses.py` (`error_response`,
  `error_response_with_traceback`, `validation_error_response`).

## Payload Handling
- Use `parse_request_payload()` to accept JSON or form submissions.
- Pass `boolean_fields={...}` for payload flags that must normalize to bool.
- Keep string trimming on unless a route explicitly needs raw text.

## Queue + Timeouts
- RQ uses Redis DB 9 (`RedisDB.RQ`) via `redis_connection_kwargs`.
- Most enqueue routes honor `RQ_ENGINE_RQ_TIMEOUT` (default 216000s).
- Run sync uses:
  - `RQ_ENGINE_RUN_SYNC_TIMEOUT` (default 86400s)
  - `RQ_ENGINE_MIGRATIONS_TIMEOUT` (default 7200s)
- Avoid silent fallbacks for missing dependencies; fail loudly so debugging is
  explicit.

## Key Route Modules (Run-Scoped)
- `session_routes.py` - issues session tokens.
- `job_routes.py` - job status/info/cancel.
- `admin_job_routes.py` - admin-only job listing/debug endpoints (`/api/admin/*`).
- `climate_routes.py`, `watershed_routes.py`, `wepp_routes.py` - core run flow.
- `landuse_routes.py`, `soils_routes.py`, `treatments_routes.py` - inputs.
- `upload_*_routes.py` - file uploads for batch/climate/landuse inputs.
- `run_sync_routes.py` - dual-role (Admin and Root) run sync + migrations.

### Fork admission

In `fork_archive_routes.py`, `fork_project` owns the admission leases through enqueue. The route checks destination access and reconciles prior work before recording the replacement plan. Inspect `_check_fork_replacement` for recovery eligibility and active-work checks, and `_prepare_requested_fork_directory` for the fenced directory mutation. Exercise the route and the retained-tree boundary with `test_rq_engine_fork_archive_routes.py`, `test_vector_archive_recovery.py`, and `test_vector_fork_retention.py`.

### Schema defaults and discovery

The ten discovery GET handlers live in `schema_defaults_routes.py`. They authorize the request before loading the run snapshot in `schema_defaults_runtime.py`. Controller defaults, hints and templates live in `schema_defaults_controllers.py`, with validation schemas in `schema_defaults_controllers_schema.py`. Both controller and operation schemas use capability fields from `schema_defaults_fields.py`.

To edit an operation's discovery metadata, find its builder in `schema_defaults_ops_<domain>.py`. The catalog in `schema_defaults_ops.py` applies availability rules and publishes operations in stable order. Common response shapes and error documentation live in `schema_defaults_descriptors.py` and `schema_defaults_operation_docs.py`. The output and geospatial modules build the artifact inventory and map metadata.

## Adding or Extending Routes
- Define `router = APIRouter()` and export it via `__all__ = ["router"]`.
- Register the router in `__init__.py` with `prefix="/api"`.
- Use `require_jwt` + `authorize_run_access` early; return canonical errors.
- Log exceptions (`logger.exception`) before returning `error_response_with_traceback`.

## Tests
- Tests live in `tests/microservices/test_rq_engine_*.py`.
- Typical run: `wctl run-pytest tests/microservices/test_rq_engine_<module>.py`.
