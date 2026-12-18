# NOAA Atlas 14 TLS recovery for WEPPcloud workers

Use this procedure for an authorized, temporary repair when the NOAA Precipitation Frequency Data Server (PFDS) omits its DigiCert intermediate. Consult the [incident tracker](../work-packages/20261218_noaa_pfds_tls/tracker.md) for the original measurements and backup names. Open a fresh record for a recurrence. Never disable validation or trust a downloaded server certificate.

## Diagnose and scope

From each production host in order, wepp1 then wepp2, use the installed wctl preset. Select only the WEPPcloud service that actually makes PFDS calls. Start with rq-worker and repeat separately for rq-worker-batch. Exclude dedicated fork/archive and catalog queues, the unrelated culvert project and the web stack. Avoid concurrent deploys. Capture the following before and after.

```bash
set -eo pipefail
cd /workdir/wepppy
hostname
pwd
date -u
df -h /
svc=rq-worker
id=$(wctl docker compose ps -q "$svc")
docker inspect -f '{{.Name}} {{.Id}} {{.Image}} {{.State.Status}} {{.State.StartedAt}} {{range .Mounts}}{{.Destination}} {{end}}' "$id"
wctl docker compose exec -T "$svc" python -B - <<'PY'
import hashlib, os, requests, ssl, urllib3
from pathlib import Path
p = Path(requests.certs.where())
print(os.uname().nodename, os.getuid(), os.getgid(), p, p.stat(), hashlib.sha256(p.read_bytes()).hexdigest())
print(requests.__version__, urllib3.__version__, ssl.OPENSSL_VERSION)
print(ssl.VerifyFlags(urllib3.util.ssl_.create_urllib3_context().verify_flags).name)
print([k for k in ('REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','SSL_CERT_FILE') if os.getenv(k)])
PY
wctl docker compose exec -T rq-worker python -B - <<'PY'
import redis
from rq import Worker
from rq.registry import StartedJobRegistry
from wepppy.config.redis_settings import RedisDB,redis_connection_kwargs
r=redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
ws=[w for w in Worker.all(connection=r) if r.ttl(w.key)>0]
from collections import Counter
print(Counter((w.hostname,tuple(w.queue_names())) for w in ws))
for q in ['default','batch']:
 print(q,'started',r.zcard(StartedJobRegistry(q,connection=r).key))
PY
openssl s_client -connect hdsc.nws.noaa.gov:443 -servername hdsc.nws.noaa.gov -showcerts </dev/null
```

Confirm host, project, service, live registrations and unmounted container-local certifi path. The December incident showed one leaf for hdsc.nws.noaa.gov, missing issuer errors 20/21 and no CA overrides. The staging check below requires the corresponding Requests error inside the worker. An expired certificate, wrong hostname, changed issuer, proxy, HTTP error, unsupported location or empty response needs separate diagnosis. Skip healthy workers. Check [NOAA PFDS](https://hdsc.nws.noaa.gov/pfds/) and [NWS operations](https://www.nco.ncep.noaa.gov/status/messages/) for notices.

## Stage and apply

The example is bound to the [recorded image and bundle](../work-packages/20261218_noaa_pfds_tls/tracker.md#production-receipts). Requalify changed images, paths, trust flags, process caching, IDs or checksums before adapting it. Confirm the current leaf issuer and independently compare the DER SHA-256 against [DigiCert's published fingerprints](https://knowledge.digicert.com/general-information/digicert-trusted-root-authority-certificates). The intermediate expires 2031-03-29 UTC. Never substitute an arbitrary issuer or replace the root set.

Copy the Python block below into a private local shell variable on the host using `recipe=$(cat <<'PY'`, the block, then `PY` and `)` on separate lines. Use this Bash function in that shell. Set the expected host and 12-character container hostname manually from the checked inventory. Do not pass secrets. The DER input is public.

```bash
expected_host=wepp1
target=REPLACE_WITH_INSPECTED_ID_PREFIX
worker_tls_step() {
    local action=$1 stamp=${2:-unused} current
    local -a as_user=()
    case "$expected_host/$svc" in
        wepp[12]/rq-worker|wepp[12]/rq-worker-batch) ;;
        *) return 1 ;;
    esac
    test "$(hostname -s)" = "$expected_host" && test "$PWD" = /workdir/wepppy || return 1
    current=$(wctl docker compose ps -q "$svc") || return 1
    test "$current" = "$id" && test "${current:0:12}" = "$target" || return 1
    test "$(docker inspect -f '{{.Image}}' "$id")" = sha256:138c93fa260e9d172b41f7f85037e8a852df9b71f8c4d5be17ffd4abba2dd0d1 || return 1
    case "$action" in
        apply|restore) as_user=(-u 0) ;;
        stage|verify|probe) ;;
        *) return 1 ;;
    esac
    printf '%s' "${encoded:-}" | wctl docker compose exec -T "${as_user[@]}" "$svc" \
        python -I -B -c "$recipe" "$action" "$target" "$stamp"
}
encoded=$(curl -fsS --max-time 15 https://cacerts.digicert.com/DigiCertGlobalG2TLSRSASHA2562020CA1-1.crt | base64 -w 0)
worker_tls_step stage
```

Require a chain to DigiCert Global Root G2, the expected candidate hash and a credible 60-minute row. Stage runs under the worker account. It tests a private bundle with REQUESTS_CA_BUNDLE only in that process. A variable exported in an exec shell cannot reach existing worker processes. The live fix atomically swaps their certifi file, affecting **all clients reading that file**. Existing TLS sessions or cached contexts may retain prior state. Host trust, images and Compose settings stay unchanged.

Run `worker_tls_step apply` once on the canary. Retain its printed backup suffix and hashes. Only apply and restore require container root. Run `worker_tls_step verify` as the service user with no override. Expect a new CSV parsed by the report reader, 19 rows, 10 intervals, a positive legacy depth and rejection of wrong.invalid. The December sample gave 36 mm/hour and 1.43 inches for the 100-year, 60-minute point. Compare registrations and start times. Stop and investigate any difference before moving on. No restart or job replay is needed.

## Rollback and retirement

For each container set `stamp` to its own backup suffix, such as `20261218T203146Z`. Run `worker_tls_step probe "$stamp"` to compare the saved original with the active file. A missing issuer with the original means the workaround is still needed. A healthy active probe alone cannot establish upstream recovery.

When the original returns HTTP 200 with quantiles, verify the full workflow against the saved file before removing the workaround. Use the service account and the same recipe, with the original selected only for this test.

```bash
backup="/opt/venv/lib/python3.12/site-packages/certifi/cacert.pem.noaa.$stamp"
wctl docker compose exec -T -e REQUESTS_CA_BUNDLE="$backup" "$svc" \
    python -I -B -c "$recipe" verify "$target" "$stamp"
```

After success run `worker_tls_step restore "$stamp"`, then `worker_tls_step verify` and repeat the inventory. For an adverse effect, roll back immediately with the same restore command even if NOAA is still broken. Record the resulting outage. Restoration requires the exact patched hash and matching original. If interrupted, compare hashes before retrying. Never overwrite an unexpected file or reuse another container's backup. Saved copies disappear with the container.

A container restart retains its writable layer. **Recreation removes this mitigation.** During the next normal release via [production policy](production-deployment-policy.md), test the pristine replacement before relying on it. If NOAA still fails, reassess the new baseline under authorization. A repaired upstream chain works alongside the same local issuer, but remove the extra issuer promptly to avoid stale trust data.

## Procedure for the December image

The following consolidates the incident commands for one container. Review the block before using the privileged steps.

```python
import sys
action, target, stamp = sys.argv[1:]
import base64, hashlib, os, ssl, stat, subprocess, tempfile, requests, urllib3
from pathlib import Path
from datetime import datetime, timezone
def require(test, reason):
    if not test:
        raise SystemExit(reason)
def digest(data):
    return hashlib.sha256(data).hexdigest()
require(os.uname().nodename == target, "wrong container")
p = Path(requests.certs.where())
require(p == p.resolve() == Path('/opt/venv/lib/python3.12/site-packages/certifi/cacert.pem'), "unexpected path")
def read_bundle(path):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and
            (s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode)) == (0, 0, 0o644), "unexpected file")
    return path.read_bytes()
old = read_bundle(p)
print(target, action, datetime.now(timezone.utc), digest(old), flush=True)
original = 'd87887200c9a705dccc937b9b83b5e67e47024c4a4b7f9dd15700c72e0f55453'
url = 'https://hdsc.nws.noaa.gov/cgi-bin/new/cgi_readH5.py?lat=38.94443&lon=-120.07724&type=pf&data=intensity&units=metric&series=pds'
if action in ('stage','apply'):
    encoded = sys.stdin.buffer.read().strip()

if action == 'stage':
    require(os.getuid() == 1002 and os.getgid() == 130, 'unexpected identity')
    require(digest(old) == original, 'baseline changed')
    require(not any(os.getenv(k) for k in ['REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','SSL_CERT_FILE']), 'check CA overrides')
    require(urllib3.util.ssl_.create_urllib3_context().verify_flags == ssl.VERIFY_X509_TRUSTED_FIRST, 'review trust flags')
    try:
        requests.get(url, timeout=10)
    except requests.exceptions.SSLError as e:
        require('unable to get local issuer certificate' in str(e), str(e))
    else:
        raise SystemExit('no missing issuer, skip')
    der = base64.b64decode(encoded, validate=True)
    require(digest(der) == 'c8025f9fc65fdfc95b3ca8cc7867b9a587b5277973957917463fc813d0b625a9', 'issuer changed')
    pem = ssl.DER_cert_to_PEM_cert(der).encode()
    with tempfile.TemporaryDirectory() as d:
        issuer = Path(d)/'issuer.pem'
        issuer.write_bytes(pem)
        subprocess.run(['openssl','verify','-show_chain','-no-CApath','-no-CAstore','-CAfile',p,issuer],check=True)
        candidate = Path(d)/'candidate.pem'
        candidate.write_bytes(old+b'\n'+pem)
        require(digest(candidate.read_bytes()) == '66f4434bc8c4963cdd3cee50941dfe60a1073fead607f1fe207c64f1718dbd47', 'candidate mismatch')
        print('candidate', digest(candidate.read_bytes()),flush=True)
        os.environ['REQUESTS_CA_BUNDLE'] = str(candidate)
        from wepppy.climates.noaa import atlas14
        csv = atlas14.download(38.94443,-120.07724,parent=d)
        print(next(x for x in csv.read_text().splitlines() if x.startswith('60-min:')))
elif action in ('apply','restore'):
    patched = '66f4434bc8c4963cdd3cee50941dfe60a1073fead607f1fe207c64f1718dbd47'
    require(os.geteuid() == 0, "requires container root")
    for parent in p.parents:
        s = parent.stat()
        require(s.st_uid == 0 and not s.st_mode & 0o022, "unsafe parent "+str(parent))
    def save(file, content):
        file.write(content)
        file.flush()
        os.fchmod(file.fileno(), 0o644)
        os.fsync(file.fileno())
    if action == 'apply':
        require(digest(old) == original, "not pristine")
        der = base64.b64decode(encoded, validate=True)
        require(digest(der) == 'c8025f9fc65fdfc95b3ca8cc7867b9a587b5277973957917463fc813d0b625a9', 'issuer changed')
        pem = ssl.DER_cert_to_PEM_cert(der).encode()
        new = old + b'\n' + pem
        require(digest(new) == patched, "unexpected candidate")
        backup = p.with_name(p.name+'.noaa.'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
        with backup.open('xb') as f:
            save(f,old)
        require(read_bundle(backup) == old, "backup mismatch")
        print("saved",backup,flush=True)
    elif action == 'restore':
        require(digest(old) == patched, "unexpected live file")
        new = read_bundle(p.with_name('cacert.pem.noaa.'+stamp))
        require(digest(new) == original, "invalid original")
    else:
        raise SystemExit("unknown action")
    with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
        candidate = Path(tmp)/'bundle'
        with candidate.open('xb') as f:
            save(f,new)
        require(read_bundle(candidate) == new and read_bundle(p) == old, "file changed")
        os.replace(candidate,p)
    require(read_bundle(p) == new, "readback error")
    print('installed', digest(new))
elif action == 'probe':
    require(digest(old) == '66f4434bc8c4963cdd3cee50941dfe60a1073fead607f1fe207c64f1718dbd47', 'wrong active bundle')
    saved = p.with_name('cacert.pem.noaa.'+stamp)
    require(digest(read_bundle(saved)) == original, 'wrong backup')
    try:
        r = requests.get(url, verify=str(saved), timeout=10)
        r.raise_for_status()
        print('original accepted',r.status_code,'quantiles' in r.text)
    except requests.exceptions.SSLError as e:
        require('unable to get local issuer certificate' in str(e),str(e))
        print('original still missing issuer')
    r = requests.get(url,timeout=10)
    r.raise_for_status()
    require('quantiles' in r.text, 'bad response')
    print('active', r.status_code, 'quantiles present')
elif action == 'verify':
    require(os.getuid() == 1002 and os.getgid() == 130, 'wrong identity')
    import logging, math
    from types import SimpleNamespace
    from wepppy.nodb.core.climate_artifact_export_service import ClimateArtifactExportService
    from wepppy.weppcloud.routes.nodb_api.climate_bp import _load_atlas14_intensity
    from wepppy.climates.noaa_precip_freqs_client import fetch_pf

    with tempfile.TemporaryDirectory() as d:
        context = SimpleNamespace(cli_dir=d, wd=d, cligen_db='2015', logger=logging.getLogger('probe'),
                                  watershed_instance=SimpleNamespace(centroid=(-120.07724,38.94443)))
        service = ClimateArtifactExportService()
        require(_load_atlas14_intensity(d) is None,'unexpected existing data')
        path = service.download_noaa_atlas14_intensity(context)
        require(path and 'millimeters/hour' in path.read_text(),'no intensity')
        data = _load_atlas14_intensity(d)
        rows = data['rows']
        require(data['recurrence'] == [1,2,5,10,25,50,100,200,500,1000] and len(rows)==19,'table shape')
        require(all(len(r['values'])==10 and r['unit']=='mm/hour' and
                    all(math.isfinite(v) and v>=0 for v in r['values']) for r in rows),'bad values')
        require(rows[4]['label']=='60-min' and rows[4]['values'][6]>0,'bad 100-year value')
        print(path.name,len(rows),rows[4],digest(path.read_bytes()),flush=True)
        context.cligen_db='legacy'
        require(service.download_noaa_atlas14_intensity(context)==path,'cache')
        pf = fetch_pf(38.94443,-120.07724)
        require(pf and pf['units']=='in' and len(pf['quantiles'])==19 and pf['quantiles'][4][6]>0,'legacy depth')
        print('depth in',pf['quantiles'][4][6],flush=True)
        host = 'hdsc.nws.noaa.gov'
        ca = os.environ.get('REQUESTS_CA_BUNDLE', str(p))
        for hostname in (host, 'wrong.invalid'):
            result = subprocess.run(
                ['openssl', 's_client', '-connect', host + ':443', '-servername', host,
                 '-verify_return_error', '-verify_hostname', hostname, '-no-CApath',
                 '-no-CAstore', '-CAfile', ca],
                input='', text=True, capture_output=True, timeout=15)
            if hostname == host:
                require(result.returncode == 0, result.stderr)
            else:
                require(result.returncode != 0 and 'hostname mismatch' in result.stderr, result.stderr)
            print(hostname, result.returncode)
        print('verified',target,datetime.now(timezone.utc))
else:
    raise SystemExit('unknown action')
```
