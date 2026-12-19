# Reproduce the local reader checks

Run from the task checkout in Bash. Use fresh local tags and a private scratch directory. The native repository must contain PR #7 and its predecessor. The Forest checkout must contain the PR #19 evidence at `cc7db4e720c83f86c62c20182c0888ecccddf811`. The earlier compatibility run supplies the fresh connected corpus and the independently compiled HBP decoder. If scratch has expired, follow the fixture preparation steps in the native receipt and Forest methods before checking hashes.

```bash
set -euo pipefail
s=$(mktemp -d)
n=/home/workdir/wepppyo3-forest-compatibility
f=/home/workdir/wepp-forest-rs-native-reporting/docs/work-packages
a=$n/docs/work-packages/20261218-forest-native-compatibility-001/artifacts
h=$f/20261216_wepppyo3_hbp22
base=cccb2e943184c4aa660708f6327f1c2efc369543
old=$(git show "$base:docker/Dockerfile" | sed -n 's/^ARG WEPPPYO3_REF=//p')
new=$(sed -n 's/^ARG WEPPPYO3_REF=//p' docker/Dockerfile)
tested=d73f71902f4b4720d9ed04f11320cf97c182a1a9
so=release/linux/py312/wepppyo3/wepp_interchange/wepp_interchange_rust.so
git -C "$n" merge-base --is-ancestor "$tested" "$new"
git -C "$n" rev-parse "$tested^{tree}" "$new^{tree}"
git -C "$n" diff --exit-code "$tested" "$new"
git -C "$n" diff --stat "$old" "$new" -- release/linux/py312
for rev in "$old" "$new"; do git -C "$n" show "$rev:$so" | sha256sum; done
mkdir -p "$s"/{new,old,cases/final,probes,parent}
git -C "$n" archive "$old" release/linux/py312 | tar -xC "$s/old"
git -C "$n" archive "$new" release/linux/py312 | tar -xC "$s/new"
git archive "$base" | tar -xC "$s/parent"
r="$s/new/release/linux/py312"
rc=0
PYTHONPATH="$r:$s/parent" WEPPPYO3_INTERCHANGE_RELEASE_ROOT="$r" \
  /home/workdir/wepppy/.venv/bin/python -B "$s/parent/docker/wepppyo3-interchange-preflight.py" \
  -- touch "$s/should-not-run" 2>"$s/before.log" || rc=$?
test "$rc" = 1
test ! -e "$s/should-not-run"
grep 'expected SHA256' "$s/before.log"
cp -a /tmp/nr5/final/{timing,inline,subsets} "$s/cases/final/"
cp -a /tmp/nr5/dry "$s/cases/"
cp -a /tmp/forest-compat.1CZ6UrEQ/{fresh,hbp} "$s/"
cp "$a"/{accept,probe}.py "$f/20261218_native_reporting/consumers.py" "$h/compare.py" "$s/probes/"
verify_inputs() {
  (cd "$s/cases" && sha256sum -c --quiet "$a/retained.sha256")
  (cd "$s/fresh" && sha256sum -c --quiet "$a/fresh.sha256")
  (cd "$s/hbp" && sha256sum -c --quiet "$h/fixtures.sha256")
}
verify_inputs
suffix=$(basename "$s" | tr '[:upper:]' '[:lower:]')
runtime=wepppy-forest-pin:runtime-$suffix
testimg=wepppy-forest-pin:test-$suffix
args=()
while read -r arg; do args+=(--build-arg "$arg"); done < <(sed -n '/^          build-args: |$/,/^          labels: |$/s/^            \([A-Z0-9_]*=.*\)$/\1/p' .github/workflows/publish-weppcloud-image.yml)
test "${#args[@]}" = 22
docker build --progress=plain --platform linux/amd64 "${args[@]}" -t "$runtime" -f docker/Dockerfile .
docker build --progress=plain -t "$testimg" -f docker/Dockerfile.test .
docker image inspect "$runtime" "$testimg" -f '{{.Id}}'
```

For both images run the following isolated checks. The extra reference comparison exercises both public report APIs against decoded daily values. Only the old-digest negative control supplies a native package mount or import override.

```bash
digest=$(sha256sum "$s/new/$so" | cut -d" " -f1)
prev=$(sha256sum "$s/old/$so" | cut -d" " -f1)
cat >"$s/probes/fresh.py" <<'END'
from pathlib import Path
import wepppyo3.wepp_interchange as w
from compare import compare, reference
path = Path('/fresh/output/H1.hbp')
assert path.read_bytes()[:12] == b'WFPHBP01\x02\x00\x02\x00'
rows = reference(Path('/controls'),path)
assert len(rows) == 365
for family in ('auto','hbp'):
    compare(w,path,rows,False,family)
print('Grand Lake',len(rows),'matched',list(rows[0]))
from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
    for source in ('tile-daily/H2.hbp','sources/H1.hbp'):
        src = str(Path('/controls') / source)
        climate, area = w.ag_fields_hbp_header(src)
        assert climate and area > 0
        dest = str(Path(tmp) / Path(src).name)
        w.combine_weighted_hillslope_pass_files([('hill',src,area)],dest,area,climate)
        read = lambda p: w.hillslope_pass_to_columns(p,1,0,pass_family='hbp')
        before, after = read(src), read(dest)
        for key in ('year','julian','runvol'):
            assert before[key] == after[key]
        print('legacy identity composition',source,len(after['year']))
END
cat >"$s/probes/identity" <<'END'
set -eu
id
umask
test "$(command -v python)" = /opt/venv/bin/python
test "$(readlink /workdir/wepppyo3)" = /opt/vendor/wepppyo3
test "$(cat /opt/venv/lib/python3.12/site-packages/wepppyo3.pth)" = /workdir/wepppyo3/release/linux/py312/
test ! -e /opt/venv/lib/python3.12/site-packages/wepppyo3
sha256sum docker/wepppyo3-interchange-preflight.py wepppy/query_engine/activate.py
python -B - <<'PY'
import hashlib,sys
from pathlib import Path
import wepppyo3 as p, wepppyo3.wepp_interchange as w, wepppy
print(sys.executable,sys.version,wepppy.__file__)
assert Path(wepppy.__file__).resolve().parent == Path('/workdir/wepppy/wepppy')
assert len([s for s in sys.path if 'wepppyo3' in s])==1
for mod in p,w,w.wepp_interchange_rust:
    path = Path(mod.__file__).resolve()
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())
    assert path.is_relative_to('/opt/vendor/wepppyo3/release/linux/py312')
PY
END
cat >"$s/probes/readers" <<'END'
set -euo pipefail
py=/opt/venv/bin/python
export WEPPPYO3_INTERCHANGE_RELEASE_ROOT=/workdir/wepppyo3/release/linux/py312
"$py" -B docker/wepppyo3-interchange-preflight.py
"$py" -B /checks/probe.py /fresh
cases=(/cases/final/timing/examples/run-files /cases/final/subsets /cases/final/inline /cases/dry)
"$py" -B /checks/consumers.py "${cases[@]}" /fresh
"$py" -B /checks/accept.py "${cases[@]}" /fresh
"$py" -B /checks/fresh.py
"$py" -B /checks/compare.py /controls "$WEPPPYO3_INTERCHANGE_RELEASE_ROOT"
END
cat >"$s/smoke" <<'END'
set -eu
s=$(dirname "$0")
image=$1
mode=$2
root=/workdir/wepppy
opts=(--rm --network none --init --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:exec --tmpfs /wc1:mode=1777 --tmpfs /geodata:mode=1777 -e PYTHONDONTWRITEBYTECODE=1 -e MPLCONFIGDIR=/tmp/mpl -w "$root")
if [ "$mode" = test ]; then
 opts+=(--user 1000:1000 -v "$PWD:$root:ro" -e HOME=/tmp -e SITE_PREFIX=/weppcloud)
else
 opts+=(--user 1000:993 -e WEPPCLOUD_DEPLOYMENT_PROFILE=production -e TEST_SUPPORT_ENABLED=false)
fi
run() { docker run "${opts[@]}" "$@"; }
run -v "$s/probes:/checks:ro" "$image" bash /checks/identity
for service in worker web; do
 if [ "$service" = worker ]; then
  entry=(--entrypoint /opt/venv/bin/python)
  command=("$root/docker/wepppyo3-interchange-preflight.py" --)
 else
  entry=(--entrypoint ./docker/weppcloud-entrypoint.sh --tmpfs /srv/weppcloud/static:mode=1777 --tmpfs /workdir/wepppy/wepppy/weppcloud/static/js:mode=1777 -e CONTROLLERS_JS_EXTRA_OUTPUTS=/srv/weppcloud/static/js/controllers-gl.js -e STATIC_ASSET_SYNC_DIR=/srv/weppcloud/static)
  command=()
 fi
 for case in ok old origin; do
  extra=()
  case "$case" in
   old) extra=(-v "$s/old/release/linux/py312:/previous:ro" -e PYTHONPATH=/previous -e WEPPPYO3_INTERCHANGE_RELEASE_ROOT=/previous);;
   origin) extra=(-e WEPPPYO3_INTERCHANGE_RELEASE_ROOT=/wrong);;
  esac
  log="$s/$mode-$service-$case.log"
  rc=0
  run "${entry[@]}" "${extra[@]}" "$image" "${command[@]}" /bin/echo HANDOFF >"$log" 2>&1 || rc=$?
  echo "$service $case exit $rc"
  if [ "$case" = ok ]; then
    test "$rc" = 0 && grep -x HANDOFF "$log" || exit 1
    grep -F "interchange SHA256: $digest" "$log"
  else
    test "$rc" = 1
    if grep -x HANDOFF "$log"; then exit 1; fi
    if [ "$case" = old ]; then grep -F "expected SHA256 $digest, found $prev" "$log"
    else grep -F 'unexpected origins:' "$log"; fi
  fi
 done
done
if [ "$mode" = runtime ]; then
 run --user 1002:130 --entrypoint /opt/venv/bin/python "$image" "$root/docker/wepppyo3-interchange-preflight.py" -- /bin/sh -ec "id; umask; echo HANDOFF"
fi
run -v "$s/probes:/checks:ro" -v "$s/cases:/cases:ro" -v "$s/fresh/examples/run-files:/fresh:ro" -v "$s/hbp:/controls:ro" "$image" bash /checks/readers
END
export digest prev
bash "$s/smoke" "$runtime" runtime
bash "$s/smoke" "$testimg" test
verify_inputs
```

## Regression checks

The first command uses the installed development preset. A preflight failure leaves a receipt and starts no tests. Use the checked candidate tag for a new, isolated Compose project. Its network is internal. The temporary alias below points only at the locally built test image.

```bash
startup=tests/docker/unit/test_wepppyo3_interchange_startup_contract.py
wctl run-pytest "$startup" || echo 'Inspect the installed preset receipt before continuing'
export COMPOSE_PROJECT_NAME="wp-pin-${suffix//./-}"
alias_tag="$COMPOSE_PROJECT_NAME-weppcloud"
if docker image inspect "$alias_tag" >/dev/null 2>&1; then exit 1; fi
docker tag "$testimg" "$alias_tag"
ctl=(wctl --project-dir "$PWD" --compose-file docker/docker-compose.test.yml)
"${ctl[@]}" up -d --wait --no-build --pull never
"${ctl[@]}" exec -T weppcloud /opt/venv/bin/python -B docker/wepppyo3-interchange-preflight.py
targets=(
tests/docker/unit/test_wepppyo3_interchange_startup_contract.py
tests/docker/test_canary_smoke_contract.py
tests/query_engine/test_activate.py
tests/query_engine/test_catalog_refresh.py
tests/wepp/interchange
tests/nodb/test_palouse_tillage_conductivity.py
tests/nodb/mods/test_ag_fields_wepp_runner.py
tests/nodb/mods/test_ag_fields_watershed_integration.py
)
"${ctl[@]}" run-pytest --profile python -- "${targets[@]}" -q -rs
"${ctl[@]}" check-test-stubs
"${ctl[@]}" run-stubtest
"${ctl[@]}" check-test-isolation "$startup"
"${ctl[@]}" exec -T weppcloud /opt/venv/bin/python tests/prepare_ci_runtime.py
"${ctl[@]}" exec -T weppcloud /opt/venv/bin/python tests/bootstrap_ci_database.py
"${ctl[@]}" run-pytest "$startup"
"${ctl[@]}" down --volumes --remove-orphans
docker image rm "$alias_tag"
for link in wepppy/weppcloud/static-src/{node_modules,.playwright-browsers}; do
  if [[ $(readlink "$link") == /opt/wepppy-ci/* ]]; then unlink "$link"; fi
done
export PATH=/home/workdir/wepppy/.venv/bin:$PATH
python3 -B -c "import runpy; runpy.run_path('tests/docker/test_canary_smoke_contract.py')['test_compose_contract_renders_only_minimum_isolated_services']()"
python3 scripts/build_forest_workflows.py --check
tools/check_agents_size.sh AGENTS.md
python3 tools/check_broad_exceptions.py --enforce-changed --base-ref "$base"
python3 tools/code_quality_observability.py --base-ref "$base" --json-out "$s/q.json" --md-out "$s/q.md"
git diff --check "$base"
wctl --project-dir "$PWD" doc-lint --path docker/README.md
```

To reproduce the two setup errors, run the following controls without Redis. The previous package must first pass the original application check. Only these controls point at that package.

```bash
run=(docker run --rm --network none --user 1000:993 -v "$s/parent:/workdir/wepppy:ro" -v "$s/old/release/linux/py312:/previous:ro" -e PYTHONPATH=/previous:/workdir/wepppy -e PYTHONDONTWRITEBYTECODE=1 -e WEPPPYO3_INTERCHANGE_RELEASE_ROOT=/previous -e REDIS_HOST=redis -e SITE_PREFIX=/weppcloud -e HOME=/tmp)
rc=0
"${run[@]}" --entrypoint ./docker/weppcloud-entrypoint.sh -e CONTROLLERS_JS_OUTPUT=/tmp/controllers-gl.js "$testimg" /bin/echo HANDOFF >$s/parent-web.log 2>&1 || rc=$?
test "$rc" = 1
grep 'Read-only file system' $s/parent-web.log
"${run[@]}" "$testimg" /opt/venv/bin/python docker/wepppyo3-interchange-preflight.py
rc=0
"${run[@]}" "$testimg" /opt/venv/bin/python -m pytest -q -rf -p no:cacheprovider tests/nodb/mods/test_ag_fields_watershed_integration.py >$s/parent-tests.log 2>&1 || rc=$?
echo "parent pytest $rc"
tail -3 $s/parent-tests.log
```
