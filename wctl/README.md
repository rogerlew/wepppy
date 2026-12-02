## **wctl (Typer CLI for WEPPcloud)**

### **Overview**

`wctl` is now a Typer-powered Python CLI that orchestrates the WEPPcloud Docker Compose stacks and the companion tooling that lives in `tools/wctl2`. The thin shell shim installed by `./wctl/install.sh` simply resolves the project root, pins the desired compose file, exports `PYTHONPATH`/`WCTL_COMPOSE_FILE`, and defers to `python -m wctl2`. Typer’s rich help/auto-completion replaces the legacy Bash wrapper and man page while keeping command names and behavior familiar.

Key design points:
- A shared `CLIContext` (see `tools/wctl2/context.py`) merges `docker/defaults.env`, optional `docker/.env` overrides, optional host overrides (`WCTL_HOST_ENV`), and any shell-provided overrides into a temporary env file that every command reuses.
- All first-class helpers are implemented as Typer subcommands, so `wctl <command> --help` shows usage, defaults, and options without maintaining a separate manual page.
- Anything that is not recognized as a Typer subcommand is forwarded to `docker compose`, with support for common prefixes (`wctl docker compose ps`, `wctl compose up`, etc.) and INFO-level logging so you can see the exact call.

### **Quick Start**

```bash
cd /workdir/wepppy
./wctl/install.sh dev     # pin docker/docker-compose.dev.yml (default)
./wctl/install.sh prod    # pin docker/docker-compose.prod.yml
# or
./wctl/install.sh wepp1   # prod + wepp1 override (adds docker/docker-compose.prod.wepp1.yml)
# or
./wctl/install.sh wepp3   # dedicated fork/archive serial worker only
# or
./wctl/install.sh worker  # pin docker/docker-compose.prod.worker.yml

# optional: install to a custom bin directory
WCTL_SYMLINK_PATH="$HOME/.local/bin/wctl" ./wctl/install.sh dev
```

The legacy `hpc` selector and `docker/docker-compose.dev.hpc.yml` are being
repurposed. Do not treat them as a supported WEPPcloud development or worker
deployment preset. Their eventual runtime contract will be documented by the
repurposing work; use `dev`, `prod`, `wepp1`, `wepp3`, or `worker` for the currently
supported stacks.

After installation you can explore the CLI via:

```bash
wctl --help
wctl run-test-profile --help
wctl docker compose config --help
```

### **Available Commands**

All commands mirror the legacy behavior, but now live under the Typer dispatcher:

- `wctl doc-lint` / `doc-catalog` / `doc-toc` / `doc-mv` / `doc-refs` / `doc-bench` – wrappers around the `markdown-doc` toolkit with argument parity.
- `wctl build-static-assets` – calls `wepppy/weppcloud/static-src/build-static-assets.sh`, adding `--prod` automatically when the installer targets the production compose file.
- `wctl restore-docker-data-permissions` – repairs ownership for `.docker-data/*` using the UID/GID from the active env file.
- `wctl run-npm` – runs host-side npm/Yarn scripts with `--prefix wepppy/weppcloud/static-src` (plain npm commands like `install`, `test`, `lint`, etc.).
- `wctl run-pytest` – default isolated candidate runner with prerequisite checks and source/runtime receipts (`pytest tests` by default). `--checkout` selects source; `--project-dir` selects Compose configuration. `run-pytest-worktree` is an alias.
- `wctl run-pytest-shared` – explicitly use the running `weppcloud` container; the checkout nonce rejects mismatched source before pytest.
- `wctl run-pytest-sharded` – executes module-level pytest shards in parallel subprocesses (no xdist), streams shard logs live, automatically reuses cached module timings for longest-first balancing when available, and prints an aggregate result summary. Start with `--workers 4` unless you have a known reason to tune higher/lower.
- `wctl run-python` – opens the project virtualenv's Python inside the container, defaulting to an interactive REPL when no script/args are supplied.
- `wctl issue-auth-token` / `revoke-auth-token` – mint or revoke WEPPcloud JWTs (e.g., `wctl issue-auth-token culvert-app --scope culvert:batch:submit --audience rq-engine --expires-in 7776000`).
- `wctl run-stubtest` – runs stubtest from the container (default targets: `wepppy.nodb.core.{climate,landuse,management_overrides,ron,soils,topaz,watershed,wepp}`).
- `wctl run-stubgen` – regenerates stubs (`python tools/sync_stubs.py`).
- `wctl check-test-stubs` / `check-test-isolation` – launch the diagnostic scripts inside the container.
- `wctl check-rq-contracts` – runs rq-engine route/checklist drift guards (`tools/check_endpoint_inventory.py` and `tools/check_route_contract_checklist.py`) inside the container.
- `wctl migrate-run` – run run-level migrations by run id (or `--wd` path) and skip already-migrated runs by default.
- `wctl run-test-profile` / `run-fork-profile` / `run-archive-profile` – drive the profile playback FastAPI service, defaulting to the canonical `backed-globule` smoke profile when no overrides are supplied.
- `wctl rq-info`: shows RQ stats for the default, batch, and fork-archive queues
  (worker registry indexes are auto-healed before `rq info` runs). It
  automatically uses `rq-worker-fork-archive` on the dedicated wepp3 host;
  `--service` remains available for explicit overrides.

Every command supports `--help`, so discovery is as simple as `wctl run-pytest --help`.

### **Docker Compose Passthrough**

If Typer cannot match the first argument to a registered command, the shim trims optional `docker compose` prefixes and delegates to Docker Compose with the context-managed env file:

```bash
wctl ps
wctl compose ps
wctl docker compose logs weppcloud
```

Each passthrough call is logged (for example, `INFO:wctl2:docker compose ps`) so you can see the exact command that was executed.

### **Environment Handling**

- The generated temp env file always starts with `docker/defaults.env` and merges optional `docker/.env` + host overrides.
- Set `WCTL_HOST_ENV` (absolute or project-relative) to point at an additional `.env` file that should be layered on top.
- Any shell environment variables referenced in the active compose file act as the final overrides – for example export `POSTGRES_PASSWORD` before calling `wctl up`.
- `WCTL_COMPOSE_FILE` is exported by the shim so Typer can reuse the selected compose file without requiring extra flags on every invocation.
- `WCTL_COMPOSE_FILE_EXTRAS` can hold additional compose files (comma or `:` separated) to apply overrides.
- `wctl show-compose-files` prints those installed-preset paths, one per line;
  deployment tooling uses this stable intent signal before inspecting rendered
  services.

### **Testing & Tooling Workflow**

Use the Typer helpers instead of crafting long `docker compose exec` commands manually:

```bash
wctl run-pytest --profile python -- tests/weppcloud/routes/test_climate_bp.py
wctl run-pytest tests --maxfail=1
wctl run-pytest-sharded --workers 4 -- tests/microservices -k openapi
wctl run-stubtest wepppy.nodb.core
wctl check-test-stubs
wctl run-npm lint
```

Because the commands execute inside the running containers (or with the correct host prefix for npm), they reflect the same environment used in production deployments.

### **Host Environment Overrides**

When a project-root `.env` exists, the CLI automatically merges it on top of `docker/defaults.env` + `docker/.env`. Relative paths provided via `WCTL_HOST_ENV` are resolved against the project directory by `CLIContext`. Temporary overrides can be added by exporting shell variables before running `wctl`.

### **Profile Playback Smokes**

The playback helpers stream directly from the `services/profile_playback` FastAPI service. Typical smokes look like:

```bash
wctl run-test-profile backed-globule --dry-run
wctl run-fork-profile backed-globule --timeout 120
wctl run-archive-profile backed-globule --archive-comment "smoke test" --timeout 120
```

All commands print the HTTP target and payload to stderr before streaming the service response.

> **Heads-up:** WEPPcloud sets authentication cookies as `Secure`, so playback can only perform automated logins against the deployment’s HTTPS host (on Forest, connect to the tailnet and use `https://forest.tail305ec9.ts.net/weppcloud`). When pointing at the internal `http://weppcloud:8000/weppcloud` endpoint you must supply your own non-secure cookie via `--cookie`/`--cookie-file`, otherwise login fails.

### **Upgrading from the Legacy Bash Wrapper**

- The legacy script, manual page, and bespoke subcommand plumbing have been removed.
- Any existing symlinks pointing at the old `wctl.sh` should be refreshed by re-running `./wctl/install.sh <env>`.
- Documentation and help are now delivered directly by Typer (`wctl --help`), so no additional man page is required.

### **Troubleshooting**

- Ensure `python3` is available and matches the runtime used inside the Docker images (3.11+).
- If `wctl` reports that the `typer` package is missing, install it for the `python3` interpreter selected by your shell:
  `python3 -m pip install --user --break-system-packages typer`.
  This can occur when `python3` resolves to a Homebrew interpreter while APT installed `python3-typer` for the system interpreter.
- If `wctl` reports that the `requests` package is missing, use the corresponding command:
  `python3 -m pip install --user --break-system-packages requests`.
- For compose passthrough issues, re-run with `wctl --log-level DEBUG docker compose …` to surface more detail (Typer accepts the global `--log-level` option before the command name).

### **Next Steps**

- Integrate the new CLI into CI pipelines (`wctl run-pytest`, `wctl docker compose config --quiet`, etc.).
- Remove any downstream references to the legacy `profile_playback_cli.py` helpers; the Typer commands are the new canonical interface.
- Keep an eye on `tools/wctl2/docs/SPEC.md` for additional enhancements (command grouping, completion scripts, richer logging).

## Test-support authentication

Production defaults to `WEPPCLOUD_DEPLOYMENT_PROFILE=production` and never
registers `/tests/api/*`. Explicit `development` or `test` plus
`TEST_SUPPORT_ENABLED=true` enables the privileged support API. Production
with support enabled refuses startup; unknown profiles also fail. Dev Compose
selects development explicitly; production Compose pins production/disabled.

Use `wctl run-playwright` for automatic one-hour WEPP_AUTH bearer minting and
injection, including runs using `--no-create-run`. No login, cookie, manual
token copying or smoke markers are needed for support provisioning/cleanup.
Remote targets require verified HTTPS; localhost/loopback may use HTTP.
The wrapper must target the environment whose container issued its token.
Direct npm smoke needs transient `SMOKE_TEST_SUPPORT_TOKEN` injection by a
trusted harness. Never save it to env files, reports, argv or URLs.

Support calls use the shared untraced HTTP helper; ordinary application calls
receive no support header. A valid support token can delete any resolvable run
in that non-production environment. See the [canonical contract](../docs/schemas/weppcloud-test-support-contract.md)
for statuses, lifetime, CSRF exemption and validation requirements.

## Isolated worktree tests

Use `wctl run-pytest --preflight-only -- tests` before a broad run.
The command creates a disposable container for the caller checkout, checks
required assets and schema before collection, and retains source-integrity
receipts. It does not remount shared services. For focused tooling tests use
`wctl run-pytest --profile python -- tools/wctl2/tests`.
See [worktree testing](../tools/wctl2/docs/worktree-tests.md) for explicit
read-only runtime reuse, preparation and receipt interpretation.

`run-pytest` now defaults to isolated execution; `run-pytest-worktree` remains an
alias. Use `run-pytest-shared` only when intentionally targeting the existing
shared container. The native Disturbed matrix is deselected by default; include
it explicitly with `--run-disturbed-matrix` for relevant changes. Its lightweight
contract tests remain selected.
