# WEPPcloud Worker Deployment Guide (Prod)
> Deploy and operate a dedicated RQ worker pool for WEPPcloud production.
> **See also:** `AGENTS.md` for repo-wide conventions.

## Scope
This guide covers deploying the worker-only stack (`rq-worker`, `rq-worker-batch`, and optional `weppcloudr`) on a separate host that connects to the main WEPPcloud Redis instance.

### Wepp3 dedicated workers

Wepp3 runs one `rq-worker-fork-archive` for serialized fork, archive and restore
jobs and one `rq-worker-query-catalog` for catalog refreshes. Each subscribes
only to its named queue. A catalog scan can overlap a fork. Wepp1 scales both
services to zero and wepp2 has neither service.

Both workers run as numeric identity `1002:130`. Both mount `/geodata/wc1` at
`/wc1`. The catalog consumer additionally needs writable `/geodata/wc1` and
`/geodata/weppcloud_runs` aliases so it can honor existing receipt paths and
coordinate with writers through the same NFS locks. All other `/geodata`
content is read-only. Match the producers' namespace and complete
`QUERY_CATALOG_ROOTS_JSON`. Verify cross-host reads, atomic replacement and
lock exclusion on the live mounts in both directions before routing work.

Do not replace this with wepp3's host-local
`roger:docker` ids; NFS authorization uses numeric ids and the host-local ids do
not match the production run-storage identity. Keep the Redis secret's host
mode at `0600`, and grant the worker identity a narrow read ACL:

```bash
sudo setfacl -m u:1002:r docker/secrets/redis_password
```

The deploy script verifies Redis and Discord secret mount readability before it
builds or stops the live worker and prints remediation if a configured secret
was replaced and lost access for uid 1002.

The compose file also mounts `discord_bot_token` at the vendor package's fixed
import path. It defaults to `/dev/null` when notifications are disabled; set
`DISCORD_BOT_TOKEN_FILE` to the host token path to enable them. This mount is
required even for fork jobs because RQ imports the shared WEPP job modules when
it resolves `project_rq.fork_rq`.

Do not deploy until the implementation gates in
`docs/work-packages/20260803_fork_archive_serial_queue/` pass. The
wepp3 preflight must verify Redis reachability/firewall scope, required secret
files, image provenance, canonical NFS mounts and permissions, time
synchronization, and out-of-band host fencing.

Inspect Redis state inside the dedicated container with
`wctl rq-info --service rq-worker-fork-archive --detail`. Independently inspect
the host with `docker compose -f docker/docker-compose.prod.wepp3.yml ps`, `docker
compose -f docker/docker-compose.prod.wepp3.yml top`, and `ps -eo pid,stat,wchan:32,cmd`
so D-state diagnosis does not depend on Redis.

Verify the effective storage identity after every recreate:

```bash
docker compose -f docker/docker-compose.prod.wepp3.yml exec rq-worker-fork-archive id
# expected: uid=1002 gid=130
```

On wepp3, install the dedicated preset and inspect the rendered service set.

```bash
./wctl/install.sh wepp3
./scripts/deploy-production.sh --print-plan
```

Build on wepp1 and load its approved immutable common image onto wepp3.
Use `--retain-images-from` with the source receipt and its SHA-256 to create a
host-specific receipt. Pass `--new-service rq-worker-query-catalog` to both
import and `--resume-retained-candidate` for first installation. Omit this flag
on subsequent deployments. Resume holds the global dequeue fence, drains both
started registries, warm-stops both workers, and verifies their storage identities
and exclusive registrations. A failed activation restores the prior images and
removes a first-install service that was previously absent. Check the catalog
consumer's configuration against a producer after the shared fence is released.

Default and batch worker pools register asynchronously. During activation the deploy script checks both current containers up to 60 times, two seconds apart, under the dequeue fence. A missing registration after the last check triggers rollback.

The deploy script re-resolves the effective Compose services after `git pull`.
If the pull changes the deployment script itself, the running process re-execs
the updated script with `--skip-pull` before building. Unknown or incomplete
worker-only topologies fail before build/stop instead of guessing service names.
The wepp3 mode prunes build cache after a successful build but skips the final,
host-wide `docker system prune -a`; broad cleanup is not required for rollout
and can block completion while Docker processes unrelated host images.

### Cutover and rollback controls

Before changing enqueue routes, put fork/archive/restore submission behind the
normal maintenance fence. Keep the old worker online and inspect both
`default` and `fork-archive` queued, started, deferred, and scheduled
registries until legacy fork/archive/restore jobs are terminal. Start the new
consumer before recreating rq-engine/UI, then verify it is the only registered
`fork-archive` worker and run a small two-job serialization check.

For rollback, fence submissions first and leave the serial worker online while
all `fork-archive` registries drain. If its process is in D-state, fence wepp3
out of service or prove the old process dead before any replacement starts.
Only then revert the enqueue routes to `default`, stop the serial worker, and
reopen submissions. Never flush Redis DB 9 to manufacture a clean drain.

Capture the output of `wctl rq-info --detail`, `wctl rq-info --service
rq-worker-fork-archive --detail`, `wctl ps`, and `ps -eo
pid,stat,wchan:32,cmd` in the rollout record before and after cutover or
rollback.

## Prerequisites
- Shared storage mounted on the worker node (same paths as the main host):
  - `/geodata` and `/geodata/wc1` (mapped to `/geodata` and `/wc1` in containers).
- Redis reachable on the private NIC of the main WEPPcloud host.
- Docker + Compose installed.
- `wctl` installed via `./wctl/install.sh`.

## Redis and UFW Setup
### 1) Redis auth
The main host Redis password is configured via the secret file:
- `docker/secrets/redis_password` (mounted to `/run/secrets/redis_password`)

Ensure Redis is started with auth (wired in `docker/docker-compose.prod.yml`) and that the worker host has the **same** password value in its own `docker/secrets/redis_password` file.

### 2) UFW rules (on the Redis host)
Allow only the worker host to reach Redis:
```
ufw allow in on <private_iface> from <worker_ip> to any port 6379 proto tcp
ufw deny 6379/tcp
```

On the worker host (if outbound is locked down):
```
ufw allow out to <redis_ip> port 6379 proto tcp
```

## Environment Variables
### Required
- `RQ_REDIS_URL` (use DB 9; **do not** embed passwords in the URL):
  - Local stack (only if Redis is on the same compose network): `redis://redis:6379/9`
  - Remote worker: `redis://<redis_private_ip>:6379/9`

### Required secret files
- `docker/secrets/redis_password`
- `docker/secrets/postgres_password`
- `docker/secrets/flask_secret_key`
- `docker/secrets/flask_security_password_salt`
- `DISCORD_BOT_TOKEN_FILE` should point to a token file (for example `docker/secrets/discord_bot_token`) when Discord notifications are enabled.
  - If `DISCORD_BOT_TOKEN_FILE` is unset, the worker compose defaults to `/dev/null` so worker startup does not fail on missing `.bot_token`.

`flask_secret_key`, `flask_security_password_salt`, and `postgres_password` are required on worker hosts because `run_sync_rq` writes migration rows by importing the Flask app + SQLAlchemy runtime.

### Optional
- `WEPPCLOUDR_CONTAINER` (defaults to `weppcloudr`)
- `RQ_WORKER_CPUSET` (defaults to `0-47` in worker compose)
- `WEPPCLOUDR_CPUSET` (defaults to `0-47` in worker compose)
- `WEPPPY_NCPU`, `PERIDOT_CPU` (batch tuning)
  - Provider API keys if the worker runs tasks that call those services:
    - `docker/secrets/opentopography_api_key`
    - `docker/secrets/climate_engine_api_key`

## Install wctl for worker stack
```
./wctl/install.sh worker
```
This pins `docker/docker-compose.prod.worker.yml` for `wctl` commands.

## Bring up the worker stack
```
wctl up -d
```

To rebuild images:
```
wctl build --no-cache rq-worker rq-worker-batch weppcloudr
```

## WeppcloudR on workers
Some RQ jobs call `docker exec` against a local `weppcloudr` container. If you want those jobs to run on the worker host, keep `weppcloudr` in the worker compose and expose the Docker socket.

If you do not want `weppcloudr` on the worker host, keep `default` workers on the main WEPPcloud host and run only `batch` workers remotely.

## CPU Pinning
Use these environment variables to control CPU ranges without editing compose:
- `RQ_WORKER_CPUSET=0-47`
- `WEPPCLOUDR_CPUSET=0-47`

Example:
```
RQ_WORKER_CPUSET=0-47 WEPPCLOUDR_CPUSET=0-47 wctl up -d
```

## Validation
### Check worker visibility
```
wctl rq-info
```
You should see worker entries for both the main host and the worker node.

Important:
- `rq-info` shows RQ worker `hostname` values, which are typically Docker container IDs (for example `9a0f1116bfe1`), not host FQDNs like `wepp2.tail305ec9.ts.net`.
- To map a reported hostname/container id back to the host:
  - On each host, run `docker ps --format '{{.ID}} {{.Names}}'`.
  - Match the ID prefix from `rq-info` to the container list.

### Validate Redis auth
Inside the worker host:
```
REDIS_PASSWORD_FILE=docker/secrets/redis_password docker/redis-cli-secret.sh -h <redis_ip> -n 9 ping
```

## Troubleshooting
### Workers show "Authentication required"
- Confirm `docker/secrets/redis_password` matches the Redis host value.
- Confirm the worker containers have `/run/secrets/redis_password` mounted (Compose `secrets:`).
- Restart workers after changing secret files (Compose secrets are file-backed but workers only read at startup).

### run-sync fails with Flask or Postgres secret errors
- If worker logs show `SECRET_KEY (or SECRET_KEY_FILE) must be configured`, verify `docker/secrets/flask_secret_key` and `docker/secrets/flask_security_password_salt` exist and are readable.
- If worker logs show Postgres auth failures (`fe_sendauth: no password supplied`), verify `docker/secrets/postgres_password`.
- Recreate workers after fixing files: `wctl up -d --force-recreate rq-worker rq-worker-batch`

### Workers appear idle while local host is busy
RQ is pull-based; lower latency or more local processes can bias job pickup. Options:
- Reduce local worker count.
- Route heavy jobs to a dedicated queue and run that queue only on the worker host.

### weppcloudr job failures
- Ensure `weppcloudr` is running on the same host as the worker that picked the job.
- Confirm Docker socket is mounted and `WEPPCLOUDR_CONTAINER` matches the container name.

### Redis unreachable from worker
- Verify UFW rules and private NIC routing.
- Validate Redis is bound to the private interface.
- Use `redis-cli` from the worker host to confirm connectivity.

### Worker host missing from `wepp1 wctl rq-info`
Use this checklist when workers do not appear in `wepp1` `rq-info` output:
1. On the worker host, verify compose env and token path:
   - `grep -nE '^(RQ_REDIS_URL|DISCORD_BOT_TOKEN_FILE)=' docker/.env`
2. Verify required files exist and are readable:
   - `ls -l docker/secrets/redis_password docker/secrets/postgres_password docker/secrets/flask_secret_key docker/secrets/flask_security_password_salt`
   - If Discord notifications are enabled: `ls -l docker/secrets/discord_bot_token`
3. Recreate worker services:
   - `wctl up -d --force-recreate rq-worker rq-worker-batch`
4. Confirm no restart loop:
   - `wctl docker compose ps rq-worker rq-worker-batch`
   - `wctl logs --tail 100 rq-worker rq-worker-batch`
5. Re-check registration:
   - On worker host: `wctl rq-info`
   - On wepp1 host: `wctl rq-info`

## Common Commands
- Tail logs: `wctl logs -f rq-worker`
- Stop stack: `wctl down`
- Inspect compose: `wctl docker compose config`
