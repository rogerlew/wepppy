# Docker Compose Developer Guide

> **See also:** [AGENTS.md](../AGENTS.md) for Development Workflow, Docker Compose (Recommended), and Common Docker tasks sections.

This guide covers both the development (`docker-compose.dev.yml`) and production (`docker-compose.prod.yml`) Docker Compose stacks for WEPPcloud.
It also covers the production worker pool stack (`docker-compose.prod.worker.yml`) used on dedicated RQ worker hosts.

The canonical web-process startup, minimum configuration, and secret inventory
is documented in
[`docs/infrastructure/weppcloud-web-runtime-contract.md`](../docs/infrastructure/weppcloud-web-runtime-contract.md).

`docker-compose.dev.hpc.yml` is a legacy configuration that is being
repurposed. It is not a supported WEPPcloud development or worker deployment
target; do not extend new worker topology into it unless its replacement
contract explicitly requires that service.

## Anonymous Project Creation

`WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION=true` is the default. Set it to
`false` in the host's gitignored `docker/.env` to require authenticated creation
through `/rq-engine/create/` (including `/rq-engine/api/create/`). Anonymous
visitors to `/weppcloud/interfaces/` see a sign-in link and informational cards;
creation forms, Start actions, and creation CAPTCHA are omitted. Logged-in users
and existing authorized service/MCP clients retain access. Run-scoped session
JWTs cannot create through this endpoint in restricted mode; use a user token
or authenticated browser session.

Both `weppcloud` and `rq-engine` must receive the same setting. Compose defaults
only an unset variable to true; empty/invalid values cause explicit configuration
failure. Accepted values, ignoring case and surrounding whitespace, are
`true/false`, `1/0`, `yes/no`, and `on/off`. Flask rejects invalid configuration
at startup; rq-engine creation responds with `503 creation_policy_configuration_error`.

For local development, apply the environment with `wctl up -d --no-deps
--force-recreate weppcloud rq-engine`. A restart alone does not update container
environment. In production, targeted web activation fails closed pending
retained-scope support. Use the reviewed full-stack retained workflow with the
installed production preset; do not use a separate deployment workflow. Verify
the nonsecret variable in both containers,
then check anonymous API denial (`403 anonymous_creation_disabled`), hidden
anonymous interface controls, and successful authenticated creation with normal
ownership. Verify unset/default anonymous CAPTCHA creation in staging before
rollout. Revert to `true` and apply the same service configuration to roll back;
existing runs require no migration.

This flag covers the named endpoint and page, not every run allocation path.
Anonymous fork retains its own access/CAPTCHA policy. Builder remains JWT-gated
and can accept a session token without an account; test-support creation remains
controlled by its separate deployment guard. Location-specific launch pages may
still show controls, but requests to the restricted endpoint are denied. Do not
disable the Cap service: login, registration, fork, and run/report viewing use it
independently. See the [creation policy](../docs/schemas/project-creation-policy.md)
for the full contract. The legacy HPC Compose target is unsupported and is not
extended by this setting; supported host overrides inherit the main Compose files.

## Deployment Environments

| Environment | Host | Domain | Compose File | Notes |
|-------------|------|--------|--------------|-------|
| **Test Production** | `forest1.local` | `forest1.tail305ec9.ts.net` | `docker-compose.prod.yml` | Production rehearsal on the private tailnet |
| **Development** | `forest.local` | `forest.tail305ec9.ts.net` | `docker-compose.dev.yml` | Development with bind mounts; Tailscale access |
| **WEPPcloud Production** | `wepp1`, `wepp2`, `wepp3` | `wepp.cloud` | Production Compose files selected by `wctl` | Host-local builds through `scripts/deploy-production.sh`; no registry dependency |
| **Prod Worker Pool** | (separate worker host) | — | `docker-compose.prod.worker.yml` | Dedicated RQ workers connected to an external Redis (no Redis/Postgres services). |
| **OpenWEPP** | Kubernetes cluster | `openwepp.org` | Kubernetes manifests | Registry-published images; separate deployment system from `wepp.cloud` |

Forest uses Tailscale Serve for HTTPS. Its former hostname, `wc.bearhive.duckdns.org`, is deprecated. On Forest, set the host overrides in `docker/.env` and check `https://forest.tail305ec9.ts.net/health` for an `OK` response after a restart. [Homelab access and configuration](../docs/infrastructure/homelab-tailscale.md)

The deployment boundary is strict: `wepp.cloud` is Docker Compose and uses
`scripts/deploy-production.sh`; `openwepp.org` is Kubernetes and may use the
container registry. Do not introduce registry, manifest-digest, or GitOps
requirements into a `wepp.cloud` rollout or recovery plan.

Production wepp3 runs one worker for `fork-archive` and one for `query-catalog`
using `docker-compose.prod.wepp3.yml`. Wepp1 and wepp2 own the default and batch
pools. Forest can enable a separate single-consumer profile for each dedicated
queue. Install the wepp3 preset once and inspect the plan before activation.
See the [worker deployment guide](prod-worker-deploy-guide.md#wepp3-dedicated-workers)
for mount parity, first-install receipt options and rollback.

```bash
./wctl/install.sh wepp3
./scripts/deploy-production.sh --print-plan
```

Project-owned configuration rollout uses four independent, strict boolean
values in the host's gitignored `docker/.env`:
`WEPPPY_PROJECT_CONFIG_READER_ENABLED`,
`WEPPPY_PROJECT_CONFIG_PRESET_WRITER_ENABLED`,
`WEPPPY_PROJECT_CONFIG_BUILDER_WRITER_ENABLED`, and
`WEPPPY_PROJECT_CONFIG_UPDATE_ENABLED`. Every production Compose topology passes
all four to its web and RQ services and defaults each to `false`; enable them
only under the initiative's accepted rollout work package.

Targeted web activation currently fails closed pending immutable retained-scope
support. Do not substitute generic `--skip-build` or direct Compose commands.

For a CAP-only repair, use `--targeted-cap`. It preserves a host-local rescue
tag for the running image, validates the candidate against disposable fresh,
populated legacy, and malformed volumes, reapplies the fixed secret ACL,
migrates only the CAP volume root and regular ledger, and recreates only CAP.
Activation requires persistence readiness plus a complete
challenge/redeem/siteverify canary. Failure automatically restores and
revalidates the rescue image; the rescue tag is never pruned by this mode.
The deploy is mutually exclusive through a repository-local host lock, and
candidate canaries are time/work bounded.

```bash
./scripts/deploy-production.sh --targeted-cap --no-flush-rq-db
```

Plain full mode derives one build target for every distinct locally buildable
image in the effective Compose topology. It must build `weppcloudr` whenever it
will recreate it, validates the worker/renderer entrypoint contract before
shutdown, and verifies every recreated long-running service before printing
the success footer. `--print-plan` displays the build, recreate, and acceptance
sets without pulling, building, stopping, or starting anything.

The script restarts itself when a pull updates its implementation and validates
the post-pull Compose topology before building. It fails closed when an active
worker-only wctl preset does not expose a supported service set.

Full, worker-pool, and dedicated wepp3 worker deployments are two-phase
retained-candidate operations:

```bash
./scripts/deploy-production.sh --build-retained-candidate
# independently collect/review evidence and publish the protected approval
./scripts/deploy-production.sh --resume-retained-candidate \
  /workdir/weppcloud-deployments/.local/dependency-security/candidates/<host-id>/<candidate-id>/receipt.json
```

Build mode does not fence RQ or stop services. Resume accepts only the canonical
private receipt, validates the same host/Docker daemon/source/wctl/configuration,
drains jobs while current containers remain running, and activates the frozen
image IDs with pull/build disabled. A post-stop failure restores and verifies the
exact prior image map before dequeue resumes. See
[dependency-security-evidence.md](../docs/infrastructure/dependency-security-evidence.md).

### Test Production (forest1.local)

Connect to the tailnet to open [WEPPcloud on Forest1](https://forest1.tail305ec9.ts.net/weppcloud/). Its former hostname, `wc-prod.bearhive.duckdns.org`, is deprecated. For a service check, request `https://forest1.tail305ec9.ts.net/health` and verify that the body is `OK`.

The test production server at `forest1.local` should **always** use the production compose file:

```bash
cd /workdir/wepppy
./scripts/deploy-production.sh --build-retained-candidate
# after the forest1 evidence approval is published:
./scripts/deploy-production.sh --resume-retained-candidate <receipt-path>
```

Forest1 release evidence must use the exact build/resume pair. A targeted deploy
is not a substitute. After resume, verify interactive
CAPTCHA in Safari and Chrome, local and OAuth login, continuity of a pre-deploy
session, and a real RQ-submitted DEVAL render with its published artifact and
receipt. Rehearse rollback and confirm targeted modes preserve non-selected
container identities before production.

Then explicitly start the profiled serial consumer on Forest:

The fork worker needs the same Discord token-file mount as the dedicated wepp3
worker: importing the shared RQ task module reads that file even for fork jobs.
The existing `DISCORD_BOT_TOKEN_FILE` setting defaults to `/dev/null` when
notifications are disabled; do not bypass this dependency by changing queues.

```bash
docker compose --env-file docker/.env -f docker/docker-compose.prod.yml --profile fork-archive up -d rq-worker-fork-archive
```

`deploy-production.sh` cleanup behavior:
- Runs `docker builder prune -af` after builds (build cache/layers only).
- Runs `docker system prune -a -f` at the end of deploy (unused images, stopped containers, and unused networks).
- Does **not** prune volumes unless explicitly requested with `--docker-prune-volumes`.
- Use `--skip-docker-prune` to disable the end-of-deploy runtime prune. The dedicated wepp3
  worker deployment always skips the broad runtime prune; its build cache is still
  pruned immediately after the image build.

Production Python services also fail startup unless the vendored
`wepppyo3.wepp_interchange` shared object matches the SHA-256 pinned in
`docker/wepppyo3-interchange-preflight.py`. The application and test images and the openwepp image publication workflow
pin the same immutable WEPPpyo3 revision. The py312 package also includes the
climate module paired with the previous daily chemistry release.
Verify actual image imports before promotion. Update that pin together with the
canonical `wepppyo3/release/linux/py312` artifact whenever the native
interchange is intentionally refreshed.

### Commit-derived private image publication

This section applies to the Kubernetes-based `openwepp.org` deployment and
isolated image compatibility testing. It does not define or modify deployment
for Docker Compose production on `wepp.cloud` (`wepp1`, `wepp2`, `wepp3`).

`.github/workflows/publish-weppcloud-image.yml` is a manually dispatched,
non-deploying workflow for the common `docker/Dockerfile` runtime. It publishes
`ghcr.io/<owner>/wepppy:sha-<full-source-SHA>` with repository-token permissions
limited to `contents: read` and `packages: write`, then reports the immutable
manifest digest. Consumers must pin `ghcr.io/<owner>/wepppy@sha256:<digest>`;
the commit tag is provenance metadata, not a deployment pin.

The Dockerfile keeps its existing branch/tag defaults for normal Compose
builds, but exposes base-image, uv-installer and sibling-repository
build arguments. The publication workflow supplies immutable base digests,
versioned installer URL, and full Git SHAs through those arguments. This does
not change any production Compose default. Review the exact current pins and
remaining external-build limits in
`docs/work-packages/20260813_weppcloud_private_canary_image/artifacts/compatibility_inventory.md`.

`docker/docker-compose.canary-smoke.yml` is an isolated compatibility harness,
not a deployment file. It contains only Caddy, WEPPcloud, and ephemeral Redis,
binds Caddy to loopback, and requires synthetic smoke inputs plus an exact
commit-tagged or digest-pinned WEPPcloud image. Always use the explicit project
name `weppcloud-canary-smoke`; never layer this file onto a production Compose
stack.

### Production Worker Pool (Dedicated RQ Hosts)

Worker-only stacks (no Flask/Caddy/Redis/Postgres) use:
- Compose file: `docker/docker-compose.prod.worker.yml`
- Guide: `docker/prod-worker-deploy-guide.md`

Key requirements for `docker-compose.prod.worker.yml`:
- `RQ_REDIS_URL` must point at a reachable Redis (DB 9). The worker compose now fails fast when this variable is unset.
- `DISCORD_BOT_TOKEN_FILE` should point to a token file (for example `./secrets/discord_bot_token`) if worker jobs can emit Discord notifications.
- Worker secret files `docker/secrets/flask_secret_key`, `docker/secrets/flask_security_password_salt`, and `docker/secrets/postgres_password` must exist on the worker host so run-sync jobs can import Flask config and write migration rows.
- `WC1_DIR` and `GEODATA_DIR` must match the host mount points (shared run storage + geodata).
- `rq-worker` and `rq-worker-batch` wait for `weppcloudr` health before startup; if you customize the report service port, keep `WEPPCLOUDR_PORT` aligned with the container port.
- `WEPPPY_ENV_FILE` controls the `env_file:` path for services. `wctl` sets it automatically; if running raw `docker compose`, set `WEPPPY_ENV_FILE=.env` and run from `docker/` to avoid `docker/docker/.env` path resolution failures.

Recommended: pin `wctl` on worker hosts and use it for ops (it generates a temporary env file and sets `WEPPPY_ENV_FILE` so `env_file:` paths resolve correctly).

```bash
cd /workdir/wepppy
./wctl/install.sh worker
wctl up -d rq-worker rq-worker-batch
wctl rq-info
```

`rq-worker` and `rq-worker-batch` now depend on `weppcloudr` health, so profile-based disabling of `weppcloudr` is not compatible with the default worker compose contract.

### Development (Local)

For local development with live code reloading:

```bash
cd /workdir/wepppy
docker compose --env-file docker/.env -f docker/docker-compose.dev.yml up --build
```

The exact RQ 2.12.0 migration requires rebuilding the shared Python image and
the separate dashboard image, then draining and recreating affected services.
Follow [RQ migration and recovery](../docs/dev-notes/rq-2-12-migration.md);
retained Redis jobs must survive, and native webhooks remain disabled.

## Dev vs Prod Differences

| Aspect | Dev (`docker-compose.dev.yml`) | Prod (`docker-compose.prod.yml`) |
|--------|-------------------------------|----------------------------------|
| **Redis storage** | Bind mount: `.docker-data/redis` | Named volume: `redis-data` |
| **Postgres data** | `.docker-data/postgres` by default; `POSTGRES_DATA_SOURCE` can select `forest-postgres-ssd` | Named volume: `postgres-data` |
| **Postgres backups** | Bind mount: `.docker-data/postgres-backups` | Named volume: `postgres-backups` |
| **Code** | Bind-mounted (live reload) | Baked into image |
| **Container names** | `wepppy-*` prefix | `docker-*-1` (compose default) |

### Dev PostgreSQL storage

Forest uses `POSTGRES_DATA_SOURCE=forest-postgres-ssd` in `docker/.env` to keep
durable PostgreSQL commits on the SSD-backed Docker data root. Other dev
deployments retain the bind-mount default. This setting selects storage; it
does not migrate data. Quiesce consumers, back up and stop PostgreSQL, copy the
complete data directory preserving ownership and modes, verify it, and only
then recreate the service with the new source. Never select an empty volume
for an existing database. Keep `fsync` and `synchronous_commit` enabled.
Backups remain on the original RAID6-backed backup path. After writes resume,
rollback requires copying the current stopped database back; the retained old
directory is no longer current.

### Isolated Python CI runtime

`docker-compose.test.yml` builds `Dockerfile.test` from the pinned common runtime
and the existing Node 20 test dependency, plus disposable
PostgreSQL and Redis for runner-02's stubtest and isolation jobs. It uses an
internal network with no host ports, runtime secrets, or Docker socket. Check
out and verify Git LFS assets before starting it: the source bind mount hides
the image's repository files. Use a unique `COMPOSE_PROJECT_NAME` per job and
`wctl --compose-file docker/docker-compose.test.yml` for all commands. Start
with `up -d --build --wait`. Finish
with `down --volumes --remove-orphans --rmi local` using that same project name. Lifecycle
locks use the existing `WEPPCLOUD_RQ_LIFECYCLE_LOCK_DIR` setting under `/tmp`;
`SITE_PREFIX=/weppcloud` matches the development stack;
transport authentication tests create fixture-owned account data rather than
reading deployment accounts.

The CI image is built locally and is not published. It builds the required shape,
GeoParquet and CSV parsers from candidate sources with provenance sidecars.
`tests/prepare_ci_runtime.py` exposes the locked image browser assets to the checkout
before the unchanged wctl preflight verifies their identity. `Dockerfile.test` defaults to
the pinned common-image digest and pins Node by digest. To test a host-local
candidate, set `WEPPCLOUD_TEST_BASE_IMAGE` to its unique local tag for the test
Compose build, and retain the resolved image ID before and after building.
Leave the variable unset to use the Dockerfile's default; an explicitly empty
value is invalid. Compose passes the variable through without repeating the pin.
Verify that the test image inherits the candidate layers and installed versions;
a source bind mount cannot update image dependencies. This override affects only
the isolated test image. Production still builds locally through the installed
`wctl` preset and `scripts/deploy-production.sh` using Docker Compose.
Node/npm plus the existing static-src
lockfile provision Playwright/Chromium under `/opt/wepppy-ci`, outside the checkout
bind mount. Image construction installs browser system dependencies as root;
the image restores its original user and Compose runs tests without privileges.
Before baseline/isolation, run the existing
`wepppy/weppcloud/controllers_js/build_controllers_js.py` builder inside the
test container: the checkout mount hides image-baked generated assets. Initialize
the empty disposable account database with `tests/bootstrap_ci_database.py`.
It refuses existing tables and creates the current model schema, using the
canonical preferences migration for its named-constraint contract. Legacy
migrations assume a pre-existing account schema; this CI bootstrap is not a
production migration procedure or validation of the complete migration history.

The runtime image pins are independent of production deployment. Update them when
native/Python dependencies change, then run the actual stubtest and isolation
gates. Do not add production mounts or credentials to satisfy CI. The full
isolation gate retains its five iterations and per-file checks; its longer job
does not change test thresholds or claim randomized coverage when the optional
randomization plugin is absent.

When the interchange API or startup artifact hash changes, first update
`WEPPPYO3_REF` in `.github/workflows/publish-weppcloud-image.yml` to the paired
published native commit. After that workflow succeeds, verify its image against
`docker/wepppyo3-interchange-preflight.py` and update the common-image digest in
`Dockerfile.test`. A source checkout bind mount does not update image-native
dependencies. The 2026-10-29 CI failure exposed both stale pins: the old image
lacked the required Roads geometry/water APIs. Native commit
`4d4c075421c4013cba99a0addc76482229e7f3f7` supplies those APIs and the DM-01
anisotropy policy, with interchange SHA256
`7f67d3a8e56066d43b2fdb1ffc5360d357d61f2fcc963190c67fe288373702ad`.

Pin the production Compose build in `docker/Dockerfile` to the same native commit. An unpinned build can resolve a revision that fails the worker startup check.

The isolated CI image also pins `WEPPPYO3_REF` in `docker/Dockerfile.test` so the baseline exercises the same interchange release as publication. Update both pins together.

The current [WEPPpyo3 release](https://github.com/wepp-in-the-woods/wepppyo3/commit/7f48029ced19c36cf7dbfeb8bf30488945fc607d)
pins Linux CPython 3.12 interchange SHA-256
`1b29710a35a14aee9fd415b2d12c9199f9b6815ac0ad82b48832b04d4be7ae63`.
This version adds Forest survey API 2 and retains the HBP 3.0 readers for files and bytes. The daily PASS reader
continues to reject 3.0. Installing this reader leaves the solver and routing profile unchanged.
Keep the production, test and common image revisions paired with the startup digest.
The [R11 private inventory](../wepppy/forest_r11.json) pins the continental survey library, Forest and CLIGEN candidates. Keep the [R10 development set](../docs/work-packages/20261226_forest_rs_soils/artifacts/r10-runtime.json) together for rollback. Neither is advertised through the ordinary registry.

### Rosetta installation

Production, development, host setup and the CI extension use the
`rosetta-ptf==0.1.0` requirement. Rebuild existing images or rerun
`scripts/setup_host_venv.sh` for a host environment. The Python import
is `rosetta_ptf`. No Rosetta checkout or LFS database is required.
Development mounts and host paths take priority over the image copy of
wepppyo3. Update the mounted py312 package to the paired revision above.
From the active environment run
`python -c "from wepppy.soils.forest_rs import kernel; print(kernel().ROSETTA_PTF_VERSION)"`.
Expect `0.1.0`. See the [survey contract](../docs/schemas/forest-rs-soil-producer-contract.md#native-rosetta-estimates).

Previous release history follows.

[WEPPpyo3 PR #8](https://github.com/wepp-in-the-woods/wepppyo3/pull/8) merged as
`66df10ff2c2b59e293d6425c740d87fc44e34a2a` with Linux CPython 3.12 interchange SHA-256
`e0f31c94583ab0cbae81f3c3f13e004b8834843716c92310f8fd4a93afc18cc0`.
The reader accepts Forest Parquet and reports HBP 2.2 and 2.3 through the existing daily PASS table.
Ordinary Rust interval hillslopes still write 2.2. Only a solver with pollutant support and
a configured hillslope panel writes 2.3. This reader update leaves the installed solver,
input selection and pollutant reporting unchanged. Daily 2.0, hourly and source-component
(SRC3) 2.1, Gregorian dates, Palouse tillage conductivity and daily chemistry remain supported.

Weighted AgFields composition rejects both 2.2 and 2.3 because it cannot preserve interval data.
Use daily 2.0 or SRC3 2.1 routing inputs. For the hourly Forest build, select
`WEPP_HBP_PROFILE=sources` when generating those routing inputs.

For Forest, stage the pinned py312 tree in a separate directory, and preserve the previous py312 tree and WEPPpy revision for rollback. Use the installed Forest development Compose configuration to switch the release bind and recreate all services using it together with the candidate application. Check the existing interchange preflight under the web and worker service identities and prepare a conventional or mulch-till hillslope with the actual worker. Restore the previous WEPPpy revision and its matching release bind together if either check fails. [Beta 6 paired reader verification](../docs/work-packages/20261210_palouse_beta6_integration/artifacts/native-runtime.md)

## Redis durability policy + RQ DB9 deploy flush policy

WEPPcloud uses a single Redis instance with multiple logical databases (DBs). Stacks that run a `redis` service enable Redis persistence by default so non-RQ state (especially Flask sessions in DB 11) survives routine redeploys and host restarts. Separately, deploy automation can intentionally clear only the RQ database (DB 9) during a deploy to drop queued/active jobs without wiping other Redis DBs.

### Behavior by environment

| Environment | Redis service? | Persistence | DB9 flush-on-deploy | Notes |
|---|---:|---|---|---|
| Dev (`docker-compose.dev.yml`) | Yes | Enabled by default (entrypoint env knobs) | Off by default (manual) | Use a manual DB9 flush when you want a clean local RQ slate. |
| Test-prod (`docker-compose.prod.yml`) | Yes | Enabled by default (entrypoint env knobs) | Off | Deployment always preserves DB9; destructive queue maintenance is a separate fenced operation. |
| wepp1 (`docker-compose.prod.yml` + `docker-compose.prod.wepp1.yml`) | Yes | Enabled by default (entrypoint env knobs) | Off | Deployment always preserves DB9; destructive queue maintenance is a separate fenced operation. |
| Prod (`docker-compose.prod.yml` + host overrides) | Yes | Enabled by default (entrypoint env knobs) | Off by default (opt-in) | DB9 flush is always scoped to RQ only; never a full Redis wipe. |
| Worker host (`docker-compose.prod.worker.yml`) | No | N/A (external Redis) | Off by default (opt-in) | Worker-only stacks must set `RQ_REDIS_URL` and do not manage Redis durability. |

Production Redis has a 90-second health check grace period. On 2026-12-24, wepp1 took 65 and 71 seconds to reload its persisted data during deployment and recovery. Services that require healthy Redis can start as soon as the authenticated probe returns `PONG`.

### Redis persistence knobs (Redis server container only)

Stacks that define a `redis` service configure durability via `docker/redis-entrypoint.sh` using env vars (defaults shown):

- `REDIS_APPENDONLY=yes`
- `REDIS_APPENDFSYNC=everysec`
- `REDIS_AOF_USE_RDB_PREAMBLE=yes`
- `REDIS_SAVE_SCHEDULE="900 1 300 10 60 10000"`

Keyspace notifications remain enabled (`notify-keyspace-events Kh`, required by preflight), and Redis auth remains enabled via the `redis_password` secret.

### Operator verification commands

Inspect durability settings (inside the Redis container):

```bash
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh CONFIG GET appendonly'
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh CONFIG GET appendfsync'
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh CONFIG GET aof-use-rdb-preamble'
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh CONFIG GET save'
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh INFO persistence'
```

Verify DB9 contents (before a flush):

```bash
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh -n 9 DBSIZE'
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh -n 9 --scan --pattern "rq:*" | head'
```

Run the deploy-policy flush (DB 9 only):

```bash
# Recommended: stop workers first to avoid races.
wctl down rq-worker rq-worker-batch

# Dry-run / require-redis controls are supported.
./scripts/redis_flush_rq_db.sh --dry-run
./scripts/redis_flush_rq_db.sh --require-redis
./scripts/redis_flush_rq_db.sh
```

### Production Backup Location

On the production host, postgres backups are stored in the Docker named volume:
```
/var/lib/docker/volumes/docker_postgres-backups/_data/
```

To inspect backups (requires root):
```bash
sudo ls -la /var/lib/docker/volumes/docker_postgres-backups/_data/
# Or via container:
docker exec docker-postgres-backup-1 ls -la /backups/
```

Backups run daily with 7-day retention. To trigger a manual backup:
```bash
docker logs docker-postgres-backup-1  # Check recent backup status
```

## Prerequisites
- Docker Desktop or a recent Docker Engine.
- `docker compose` plugin (v2).
- Secret files under `docker/secrets/` (gitignored) as defined in `docs/infrastructure/secrets.md`.
- The root `.dockerignore` excludes host `.env` files and `docker/secrets/` from the common image. Compose reads configuration on the host and mounts each service’s declared secrets at runtime.
- Optional non-secret overrides in `docker/.env` (gitignored). Defaults live in `docker/defaults.env` (committed).

```bash
# Non-secret overrides only (optional).
cat > docker/.env <<EOF
UID=$(id -u)
GID=$(id -g)
WC1_DIR=/wc1
GEODATA_DIR=/wc1/geodata
PRISM_CACHE_DIR=/wc1/cache/prism
CADDY_FILE=./caddy/Caddyfile
EXTERNAL_HOST=forest.tail305ec9.ts.net
EXTERNAL_HOST_DESCRIPTION=forest.local
CAP_SITE_KEY=your-public-site-key
EOF
chmod 600 docker/.env

# Secrets as files (examples; do not commit).
install -d -m 700 docker/secrets
python -c 'import secrets; print(secrets.token_urlsafe(64))' > docker/secrets/flask_secret_key
python -c 'import secrets; print(secrets.token_urlsafe(32))' > docker/secrets/flask_security_password_salt
python -c 'import secrets; print(secrets.token_urlsafe(64))' > docker/secrets/wepp_auth_jwt_secrets
python -c 'import secrets; print(secrets.token_urlsafe(64))' > docker/secrets/agent_jwt_secret
python -c 'import secrets; print(secrets.token_urlsafe(64))' > docker/secrets/wepp_mcp_jwt_secret
python -c 'import secrets; print(secrets.token_urlsafe(32))' > docker/secrets/postgres_password
python -c 'import secrets; print(secrets.token_urlsafe(32))' > docker/secrets/redis_password
python -c 'import secrets; print(secrets.token_urlsafe(32))' > docker/secrets/dtale_internal_token
python -c 'import secrets; print(secrets.token_urlsafe(32))' > docker/secrets/cap_secret

# Provider-issued API keys (required when using those integrations).
printf '%s\n' "your-opentopography-key" > docker/secrets/opentopography_api_key
printf '%s\n' "your-climate-engine-key" > docker/secrets/climate_engine_api_key

chmod 600 docker/secrets/*
```

The D-Tale internal secret also signs private launch tickets and scoped viewer
cookies. `DTALE_PRIVATE_LAUNCH_TTL_SECONDS` defaults to 60 seconds and
`DTALE_PRIVATE_ACCESS_TTL_SECONDS` defaults to 3600 seconds. Changing the secret
invalidates outstanding private viewer sessions; public D-Tale tables do not use
these capabilities. Private viewers recheck current authorization on each
request. Browse, D-Tale, and Query Engine therefore mount the existing Redis
and Postgres secrets for revocation/session and live feature-group membership
reads. Query Engine also mounts the existing WEPP JWT verification secret for
its browser-facing protected routes; its MCP signing secret remains separate.

> To run everything as `roger:docker`, set `UID=1000` and `GID=$(getent group docker | cut -d: -f3)` (typically `993`). Ensure the group exists on the host; Compose passes numeric ids straight through.

## wctl (weppcloud control)
The historic PRISM bulk client uses `PRISM_CACHE_DIR` (default
`/wc1/cache/prism`) as a persistent **container-side** cache path. Set an override
in `docker/.env`; it must resolve inside an existing writable bind mount shared
by the workers that should reuse data. `.env` does not add a bind mount or change
running containers. Apply it during the normal service recreation workflow.
No root-owned cache provisioning or permission changes are required; the client
creates its directories as the service user. See the [PRISM cache contract](../docs/dev-notes/prism-800m-client-design.md#implemented-bulk-api-and-docker-configuration)
for the API, source provenance, freshness failures and recovery.

`wctl` is the supported wrapper for `docker compose` (see `wctl/install.sh`). It merges `docker/defaults.env` plus optional `docker/.env` + host overrides, escapes `$` for Compose interpolation, and sets `WEPPPY_ENV_FILE` for `env_file:` wiring.

The production and development images build the Git LFS Debian package and Quarto’s esbuild client in isolated Go stages. When updating the tooling, verify Git LFS built-in help and the PATH report. The Git LFS builder checks the reviewed go.mod and go.sum. [Component qualification](../docs/work-packages/20261123_production_grype_remediation/artifacts/20261123_git_lfs_build.md)

The common image installs a SHA-256-verified Docker CLI for the WEPPcloudR renderer. When updating its version, update the upstream CLI-only archive checksum in both Dockerfiles and verify a DEVAL render through the new client.

The Docker Compose v2 plugin is an expected prerequisite for Compose-backed
tests and local stack operations. Some `wctl run-pytest` environments provide
the Docker CLI inside `weppcloud` without the Compose plugin; in that case the
canary contract test explicitly skips with an environment reason. This is an
expected capability difference, not a canary contract failure. Run the test on
the host or in a runner with `docker compose version` available to exercise it.

One-time install (pins the default compose file for the host):

```bash
./wctl/install.sh dev|prod|wepp1|wepp3|worker
```

Common commands:

```bash
wctl ps
wctl logs -f rq-worker
wctl rq-info
wctl docker compose config
```

## Service Catalog

| Service        | Purpose | Ports | Notes |
|----------------|---------|-------|-------|
| `weppcloud`    | Main Flask application served via Gunicorn | 8000 | Depends on Redis & Postgres; receives `/weppcloud/*` traffic from Caddy. |
| `status`       | Go WebSocket bridge (`services/status2`) for live run telemetry | 9002 | Consumes Redis pub/sub (DB 2). |
| `preflight`    | Go microservice (`services/preflight2`) that streams readiness state | 9001 | Requires Redis keyspace notifications (`notify-keyspace-events Kh`). |
| `browse`       | Starlette browse/download microservice | 9009 | Handles `/weppcloud/runs/.../browse|download|gdalinfo`. |
| `query-engine` | FastAPI (Uvicorn) for analytical lookups | 8041 | Reload enabled for dev loop. |
| `rq-engine`    | FastAPI (Uvicorn) for RQ job polling endpoints | 8042 | Serves `/rq-engine/api/*` jobinfo/jobstatus polling. |
| `weppcloudr`   | R (Plumber) renderer for WEPPcloud reports | 8050 | Serves `/weppcloudr/*`; mounts R templates and run volumes; caches rendered HTML in run export dirs. |
| `rq-worker`    | RQ worker pool servicing Redis queue DB 9 | — | Shares code volume; respects `UID`/`GID`. |
| `rq-worker-batch` | RQ worker pool for batch queue (long-running jobs) | — | 4 workers, 8GB shm, higher resource limits. |
| `rq-worker-fork-archive` | Single worker for fork, archive-create, and restore | — | One process; production runs only on wepp3. |
| `rq-worker-query-catalog` | Refresh query-engine catalogs | — | One process on wepp3. |
| `redis`        | Redis 7.4 | 6379 | Dev: `.docker-data/redis`, Prod: `redis-data` volume |
| `postgres`     | PostgreSQL 16 | 5432 | Dev: `.docker-data/postgres`, Prod: `postgres-data` volume |
| `caddy`        | Reverse proxy + TLS terminator (dev: HTTP only) | 8080 | Serves static assets and forwards to upstream services. |
| Legacy profiles (`metquery`, `wmesque`, `wmesque2`) | Optional legacy web services | 8004, 8003, 8030 | Activated via `--profile legacy`. |
| `webpush`      | Placeholder container for future WebPush service | — | No-op until implemented. |

### Scaling rq-worker-batch

In `docker-compose.dev.yml`, `rq-worker-batch` uses a fixed `container_name`, so Compose scaling is not available. To add a second pool without interrupting the stack, clone the existing batch worker configuration and start another container on the same network.

In `docker-compose.prod.worker.yml`, `rq-worker-batch` does not set `container_name`, so Compose scaling works (each container already runs a multi-process `rq worker-pool -n ...`).

Preparation (one-time):
```bash
# Store the batch worker env in the repo (ignored by git).
mv /tmp/wepppy-rq-worker-batch.env docker/wepppy-rq-worker-batch.env
```

Start a second batch worker pool:
```bash
# docker/wepppy-rq-worker-batch.env should include non-secret env only (no passwords/tokens),
# including RQ_REDIS_URL=redis://<reachable-host>:6379/9.
docker run -d \
  --name wepppy-rq-worker-batch-2 \
  --network wepppy-net \
  --cpuset-cpus "0-39" \
  --shm-size 8g \
  --ulimit nofile=1000000:1000000 \
  --user 1000:993 \
  --workdir /workdir/wepppy \
  --env-file docker/wepppy-rq-worker-batch.env \
  -v "$(pwd)/docker/secrets/redis_password:/run/secrets/redis_password:ro" \
  -v "$(pwd)/docker/secrets/postgres_password:/run/secrets/postgres_password:ro" \
  -v "$(pwd)/docker/secrets/flask_secret_key:/run/secrets/flask_secret_key:ro" \
  -v "$(pwd)/docker/secrets/flask_security_password_salt:/run/secrets/flask_security_password_salt:ro" \
  -e POSTGRES_PASSWORD_FILE=/run/secrets/postgres_password \
  -e SECRET_KEY_FILE=/run/secrets/flask_secret_key \
  -e SECURITY_PASSWORD_SALT_FILE=/run/secrets/flask_security_password_salt \
  --volumes-from wepppy-rq-worker-batch \
  --init wepppy-dev \
  bash -lc 'exec /workdir/wepppy/docker/rq-worker-startup.sh 4 batch'
```

Inspect and stop:
```bash
wctl rq-info
docker stop wepppy-rq-worker-batch-2
docker rm wepppy-rq-worker-batch-2
```

### Networking
- All services share the default Compose network; Caddy resolves others by container name.
- External access happens through Caddy on `http://localhost:8080`. It proxies:
- `/weppcloud/static/*` directly from the mounted repo (`wepppy/weppcloud/static`) using Caddy’s `file_server`.
- `/weppcloud/usersum/static/*` directly from the mounted repo (`wepppy/weppcloud/routes/usersum/static`) for Usersum-bundled reference assets.
- `/weppcloud/*` to the Flask app, preserving `X-Forwarded-*` headers.
- `/rq-engine/*` to the rq-engine FastAPI service for jobstatus/jobinfo polling and upload-capable endpoints (Caddy strips `/rq-engine` and forwards `X-Forwarded-Prefix: /rq-engine`; extended upstream timeouts apply there).
- `/weppcloud/runs/.../(browse|download|aria2c.spec|gdalinfo)` to the Starlette browse microservice.
- `/weppcloudr/*` to the Plumber renderer (port 8050) for report generation (Deval in the Details).
- `/weppcloud-microservices/status` and `/weppcloud-microservices/preflight` to the Go microservices.

### Volumes & Bind Mounts
- Source code (`../`) plus sibling repositories (`../../wepppy2`, `../../weppcloud-wbt`, etc.) are bind-mounted read-write into every Python container so code changes reflect instantly.
- Redis and Postgres use dedicated host directories under `../.docker-data/` for persistence.
- Caddy mounts the static assets read-only (`../wepppy/weppcloud/static:/srv/weppcloud/static:ro`).
- Caddy also mounts Usersum static assets read-only (`../wepppy/weppcloud/routes/usersum/static:/srv/usersum/static:ro`).
- The `weppcloudr` container binds the R service repo (`../weppcloudR`), the legacy template repo (`../WEPPcloudR`), run storage mounts (`${GEODATA_DIR}`, `${WC1_DIR}`), and a persistent `weppcloudr-renv-cache` volume for R package caches.

## Runtime User and Group
The shared Compose anchor sets `user: "${UID:-1000}:${GID:-993}"`, so by default every service runs as `roger` (uid `1000`) and `docker` (gid `993`). Adjust `docker/.env` if your host uses different ids or you prefer to inherit the active shell user.

The dedicated wepp3 worker is pinned to the production NFS identity
`1002:130`. Its host secret remains mode `0600` and must grant uid 1002 a read
ACL (`sudo setfacl -m u:1002:r docker/secrets/redis_password`); the production
deploy script checks this before disrupting the running worker.
The wepp3 compose also follows the worker-pool Discord import contract by
mounting `${DISCORD_BOT_TOKEN_FILE:-/dev/null}` at weppcloud2's fixed token
path, so shared RQ modules remain importable when notifications are disabled.

### Switching to `www-data:webgroup`
1. Confirm the ids on the host:  
   ```bash
   id www-data   # typically uid=33
   getent group webgroup
   ```
2. Update `docker/.env`:
   ```env
   UID=33
   GID=1234   # replace with webgroup gid
   ```
3. Recreate containers:  
   ```bash
   docker compose --env-file docker/.env -f docker/docker-compose.dev.yml up -d --build
   ```

If you want shells inside the containers to show `www-data@...` instead of `I have no name!`, add a matching `/etc/passwd` entry in the Dockerfile or via an entrypoint script so the uid resolves to a username.

## Common Workflows
- **Rebuild only the core app**  
  `docker compose --env-file docker/.env -f docker/docker-compose.dev.yml up --build weppcloud`

- **Tail logs for the status microservice**  
  `docker compose -f docker/docker-compose.dev.yml logs -f status`

- **Run database migrations (inside app container)**  
  `wctl exec -T weppcloud flask --app wepppy.weppcloud.app db upgrade`

- **Inspect Redis**  
  `docker compose -f docker/docker-compose.dev.yml exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh'`

- **Stop everything**  
  `docker compose -f docker/docker-compose.dev.yml down`

## Troubleshooting
- **Static assets 404** — ensure the Caddy container is up and the repo is mounted. The file server path is `/srv/weppcloud/static`; missing files there won’t be proxied to Flask.
- **Browse service returns “Run '' either doesn’t exist” on `/browse/` URLs** — this means Caddy routed the request to the Flask app instead of the browse microservice (you’ll see `Server: gunicorn` in the response). Verify in `docker/caddy/Caddyfile` that the browse/dtale/download/gdalinfo matchers stay **above** the catch-all `handle_path /weppcloud*` block; re-ordering those blocks causes this symptom.
- **Permission denied when writing to bind-mounted directories** — double-check `UID`/`GID` in `docker/.env` and recreate containers. Existing files created with old ids may need a `chown`.
- **`I have no name!` shell prompt** — indicates the uid lacks an `/etc/passwd` entry. Adjust the Dockerfile if cosmetic prompts matter.
- **Redis connection errors on startup** — the microservices depend on Redis; ensure `redis` comes up cleanly, that keyspace notifications include `Kh`, or restart dependent containers (`docker compose ... restart status preflight browse`).
- **Docker Compose unavailable in a test environment** — the canary contract test skips when `docker compose version` is unavailable (for example, when the container has the Docker CLI but not the Compose v2 plugin). Install or expose the Compose v2 plugin to run that contract check; this is an expected environment limitation for the skipped run.
- **`ModuleNotFoundError: No module named 'wepppyo3'` at weppcloud boot** — dev images now vendor a fallback `wepppyo3` release at `/opt/vendor/wepppyo3/release/linux/py312` and the `weppcloud` entrypoint logs the active import path. If logs show the fallback path, the bind mount (`../../wepppyo3:/workdir/wepppyo3`) is missing or incomplete; restore that repo path and restart.
- **`ModuleNotFoundError: No module named 'whitebox_tools'` at weppcloud boot** — dev images now vendor a fallback WBT module at `/opt/vendor/weppcloud-wbt/WBT/whitebox_tools.py` and the `weppcloud` entrypoint logs the active import path. If logs show the fallback path, the bind mount (`../../weppcloud-wbt:/workdir/weppcloud-wbt`) is missing or incomplete; restore that repo path and restart.
- **Worker pools crash trying to connect to `redis:6379`** — `docker-compose.prod.worker.yml` does not run a `redis` service. Use the secrets-as-files contract: set `RQ_REDIS_URL=redis://<redis_host>:6379/9` and provide `docker/secrets/redis_password`. Retained-candidate deployment rejects inline-password URLs; migrate any legacy pre-secrets stack before building a candidate. Use `wctl rq-info` to confirm workers registered.
- **Workers fail during Redis AOF/RDB load windows** — `rq-worker` and `rq-worker-batch` now gate startup on Redis `PING` readiness and then sleep for `RQ_WORKER_STARTUP_DELAY_SECONDS` (default `5`). Tune with:
  - `RQ_REDIS_WAIT_TIMEOUT_SECONDS` (default `300`)
  - `RQ_REDIS_WAIT_INTERVAL_SECONDS` (default `1`)
  - `RQ_REDIS_PROBE_CONNECT_TIMEOUT_SECONDS` (default `5`)
  - `RQ_REDIS_PROBE_SOCKET_TIMEOUT_SECONDS` (default `5`)
  - `RQ_WORKER_STARTUP_DELAY_SECONDS` (default `5`)
- **Worker pools crash with `...discord_bot/.bot_token` missing** — set `DISCORD_BOT_TOKEN_FILE` to a readable token file (for example `./secrets/discord_bot_token`) and recreate workers. The compose default mounts `/dev/null` to satisfy import-time token file reads when Discord notifications are disabled.
- **`run-sync` jobs fail with `SECRET_KEY (or SECRET_KEY_FILE) must be configured` or Postgres auth errors** — ensure worker hosts provide `docker/secrets/flask_secret_key`, `docker/secrets/flask_security_password_salt`, and `docker/secrets/postgres_password`, then recreate `rq-worker` (and `rq-worker-batch` if needed).
- **`wctl rq-info` shows unknown hostnames** — `rq-info` worker hostnames are usually Docker container IDs, not machine FQDNs. Use `docker ps --format '{{.ID}} {{.Names}}'` on each host to map IDs to the owning host/services.
- **Workers are visible on worker host but not on wepp1** — verify both stacks point at the same `RQ_REDIS_URL` target and DB 9, then recreate worker services and re-check from wepp1.

Refer back to this document whenever you add services, change ports, or adjust the proxy topology so the Compose stack stays in sync with production expectations.

---

## Production Deployment Guide

See also: `docs/infrastructure/secrets.md`, `docs/mini-work-packages/20260213_secrets_migration.md`.

This stack uses Docker Compose `secrets:` mounted to `/run/secrets/<secret_id>` with `*_FILE` env vars.
Do not place secret values in `docker/.env`.

### Pre-Deployment Checklist

- Secrets: populate `docker/secrets/` on the host (mode `0600`), one file per secret ID.
- Non-secrets: keep host-specific overrides in `docker/.env` (optional). Base defaults live in `docker/defaults.env`.
- Static assets: run `wctl build-static-assets --prod` (or follow the static-src build steps if you are not using `wctl`).
- Data: verify `/wc1` and `/geodata` exist and are mounted correctly.

### Deploy (Recommended: wctl)

```bash
cd /workdir/wepppy
./wctl/install.sh prod
wctl down
wctl build
wctl up -d
wctl ps
wctl logs -f weppcloud
```

### Verify

For forest/forest1, follow [homelab Tailscale access](../docs/infrastructure/homelab-tailscale.md).
Use the configured hostname and verify the `OK` body; an unmatched localhost Host
can receive an empty Caddy HTTP 200. Homelab login uses local passwords only.

```bash
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8080/health
wctl exec redis sh -lc '/usr/local/bin/redis-cli-secret.sh ping'
wctl exec postgres pg_isready -U wepppy -d wepppy
```

Notes:
- `wctl docker compose config` should only show `*_FILE` paths (no secret values).
- Rotate secrets by updating the underlying files and restarting all dependent services together.

### Production vs Development Differences

| Aspect | Development (`dev.yml`) | Production (`prod.yml`) |
|--------|------------------------|------------------------|
| **Code mounting** | Bind mount (live reload) | Copied into image |
| **Static assets** | Served by Flask (dev mode) | Pre-built, served by Caddy |
| **User** | `${UID}:${GID}` from env | `roger:docker` (1000:993) |
| **Vendors** | .pth files to sibling repos | Cloned into `/opt/vendor` |
| **Dependencies** | Shared host packages | Bundled in image |
| **Rebuild freq** | Rare (only for deps) | Every deployment |
| **Health checks** | Optional | Enforced |

### Agent Deployment Workflow

For AI agents performing deployments:

1. **Preflight checks:**
   - Verify git branch/commit
   - Confirm required secret files exist under `docker/secrets/` (mode `0600`)
   - Confirm static assets are built
   - Verify data directories (`/wc1`, `/geodata`) are accessible

2. **Build phase:**
   - Run `docker compose -f docker/docker-compose.prod.yml build`
   - Expect 10-15 min for fresh builds
   - Monitor for errors in build output

3. **Deploy phase:**
   - Stop existing containers: `docker compose -f docker/docker-compose.prod.yml down`
   - Start new containers: `docker compose -f docker/docker-compose.prod.yml up -d`
   - Wait for health checks to pass

4. **Verification phase:**
   - Run smoke tests (curl endpoints)
   - Check logs for errors
   - Verify services are responding

5. **Monitoring:**
   - Watch logs for 5-10 minutes post-deployment
   - Check resource usage with `docker stats`
   - Test critical user workflows

6. **Rollback trigger:**
   - If any critical service fails health checks after 5 minutes
   - If error rate in logs exceeds acceptable threshold
   - If user-reported issues indicate regression

### Production Checklist Summary

- [ ] Secret files (`docker/secrets/*`) configured (no secret values in `docker/.env`)
- [ ] Static assets built on host (`npm run build` + copy to static/)
- [ ] Latest code pulled from git
- [ ] Docker images built successfully
- [ ] Old containers stopped gracefully
- [ ] New containers started and healthy
- [ ] Smoke tests passing (HTTP 200 on key endpoints)
- [ ] Logs reviewed for errors
- [ ] Database connectivity verified
- [ ] Redis operational
- [ ] Static assets accessible (404s resolved)
- [ ] Monitoring established

The [2026-11-24 common image](https://github.com/rogerlew/wepppy/actions/runs/45485485437) includes Authlib 1.9.10 and joserfc 1.8.0 from the application requirements. The previous CI image predated those pins and failed to import the OAuth blueprint during disposable database setup.

### CI Comrak and PRISM runtime alignment (2026-11-21)

The [baseline job](https://github.com/rogerlew/wepppy/actions/runs/44933644862/job/136937190372)
failed during database bootstrap because its Python environment lacked
`comrak`. The stubtest job had already passed. The next common image cleared
bootstrap but still lacked the native `raw_tdmean_c` API required by PRISM.

`Dockerfile.test` uses the digest published by the
[common-image build for `2dfde16fb`](https://github.com/rogerlew/wepppy/actions/runs/44942315781).
That revision includes the pinned `comrak-ext` dependency and WEPPpyo3
`af3b5c977bbdae576fadec929620412732824ad1`, which supplies the updated climate
extension without the retired PRISM analysis sidecars.

### CI native alignment acceptance (2026-10-29)

The [common-image build for `84412a38b`](https://github.com/rogerlew/wepppy/actions/runs/40813271338)
published digest `sha256:7619a9fc9b3e8adf1e09b65b4a0aa9a995c30fface90561bdc509411074b6cfb`,
which was pinned by `Dockerfile.test` at the time. The isolated test Compose
project accepted the required interchange SHA from
`/opt/vendor/wepppyo3/release/linux/py312/`.
Startup-contract, anisotropy, developer-mode and Roads publication checks passed
(62 tests), as did the complete eight-module stubtest suite and test-stub checks.
Focused startup-file isolation passed with one unchanged-order iteration and
per-file state checks; this is not exhaustive randomized isolation evidence.
The separate [Roads receipt follow-up](../docs/dev-notes/roads-project-render-contention.md#publication-provenance-follow-up-2026-10-29)
records the previously unacknowledged render-only source delta without changing
historical model results. No production deployment is part of this CI repair.

Redis credential transport follows the [canonical contract](../docs/schemas/redis-credential-transport-contract.md).
The entrypoint generates a private runtime ACL file; health and operator probes
use `/usr/local/bin/redis-cli-secret.sh`. RQ uses `wepppy.config.rq_redis` with
an empty `--url` override. Do not put the password in URLs or arguments.
For `docker-compose.canary-smoke.yml`, set `WEPPCLOUD_SMOKE_REDIS_PASSWORD_FILE`
to a private synthetic secret file; the previous plaintext environment setting
is no longer consumed.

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

Legacy `docker-compose.dev.hpc.yml` is unsupported for support smoke: absent
profile remains production and enabling support fails. Canary Compose does not
enable support. Forest1 uses production Compose and inherits production absence.

The shared dev profile applies to every service that lazily imports Flask for
ownership/auth checks, including browse, download, D-Tale, query-engine,
rq-engine and workers. Production and worker shared environments pin
production/disabled too; web-only profile configuration is insufficient.


### Isolated browser and Status2 CI checks

`docker-compose.browser-test.yml` extends the existing test runtime with explicit
`test` deployment identity and ephemeral `/wc1/runs` storage. It publishes no ports.
`tests/ci_browser_runtime.py` initializes an empty account database, creates an
in-memory disposable account and token, mounts the app at `/weppcloud` on loopback,
and runs the existing browser suites. The existing CAP service supplies real login
challenges; the existing RQ API runs on a second private loopback socket for session
tokens. Both use disposable fixture credentials; browser cookies are deleted when
the helper exits and containers are removed by unconditional job cleanup. The helper
requires image-owned browser assets prepared by `tests/prepare_ci_runtime.py`;
foreign asset directories or mismatched package manifests fail explicitly. Only the
browser/application container has outbound access for the page's existing public
CDN scripts; databases and CAP remain on the internal network.
Recreate the project between suites because
the fixture refuses an already populated database. Reports live under
`wepppy/weppcloud/static-src/test-results/` and `playwright-report/`.

`docker-compose.status-smoke-test.yml` builds the actual Status2 service and its
existing authenticated smoke client. It uses job-local Redis and signing material,
no host secrets and no published ports. A successful run reports five delivered
status frames and a latency summary. Use a unique `COMPOSE_PROJECT_NAME` and run
`down --volumes --remove-orphans --rmi local` after either runtime, including failures.
The existing developer `scripts/run-status2-smoke.sh` remains available for deliberate
checks against a configured development stack.
