# CLIGEN worker image and runtime check

**Passed the local image and executable check on 2026-12-24 at 05:26 UTC.**
The production profile used the protected Linux 6.0.0 installation. A missing
installation blocked generation even with a valid checkout copy. A sample
31-year run reproduced the legacy daily records. The full file hashes differ.

## Scope and inputs

This was a disposable image assembled from the working tree above
`6c206371a449264fb144209873ec084b2bdb1999`. It exercised the production
release-copy instructions, the actual verifier and Python launchers.
No live containers, credentials, sockets, registry pulls or project data
were used. Deployment still needs the full candidate image, real storage
mounts and queue, worker startup and end-to-end project preflight.

| Input | SHA-256 |
| --- | --- |
| Local amd64 base `wfr130check-weppcloud:latest` | `4132dc0cb4ea77d6b43c08b8e750a96cef60b8581f262d5c0750989528200d5b` |
| Disposable image | `618aaf4baca623a3efc0e7d4c68f692766edaa730d0ed475a52d3aab33e42907` |
| `docker/Dockerfile` lines 150–157 including trailing blank line | `241010993e9d5967bc96cc53ee80bc8867f5df137ce6dff00b2bd5351611341d` |
| `cligen.py` | `d7301c4da5d8c222802d35c589fe73adf81858f4c6c23ee5bd8c4ec530b7ef2f` |
| `rust_release.py` | `5851affb5cdbaf57044aeba89047205f85a2e3423cfe0d1e16bbcb799d7b5dc3` |
| `rust_adapter.py` | `a5fa53f7a3bf02349e91d482fc4fbb3dd14644a48a1b41b09ab85c6db2792424` |
| 2015 New Meadows station `id106388.par` | `63d7d5185480279d7160d1b7301c54cc2ab2396e6aac8218a5c28c89bd9f7b65` |

## Rehearsal and controls

1. Stage the listed modules under `wepppy/climates/cligen/` with its
   `__init__.py`, `binary_provenance.py`, the station in `2015_par_files/`,
   the verified [legacy pair](comparison.md) and the entire
   [Rust distribution](20261223_security_review.md) in `bin/`.
   Use the base above as root with build arguments `APP_UID=1002`
   and `APP_GID=130`. Apply the unchanged [Dockerfile block](../../../../docker/Dockerfile#L150-L157)
   from the application COPY through the release chmod. Set
   `WEPPCLOUD_DEPLOYMENT_PROFILE=production` and `USER 1002:130`.
   This numeric worker identity matches the defaults in
   [production worker Compose](../../../../docker/docker-compose.prod.worker.yml).
2. Build locally without networking. Run single-use containers with no
   network, all capabilities dropped, no new privileges and a temporary
   `/tmp`. Observed UID 1002, primary and only group 130, umask 0022,
   Python 3.12.13 and glibc 2.41.
3. On a writable container layer, the worker could write the checkout
   executable. It could not write the root-owned `/opt/cligen-rs-6.0.0`
   directory (0755), executable (0755), sidecar (0644) or any ancestor.
   `verify_release()` returned the protected executable. Both `--version`
   and `capabilities --json` agreed with the verified release.
4. On a read-only root filesystem, mount an empty directory over the
   protected installation. Verification raised `CligenReleaseError`
   despite the checkout binary. In a fresh container mask the checkout
   release directory instead and bind an empty, writable local scratch
   directory at `/wc1`. Verification and generation succeeded from `/opt`.
   The worker created and removed its own output directories. All temporary
   containers, the test image and the bind-mount scratch were removed.

## Local cost sample

The table reports the revised adapter with unique receipt filenames,
retested after the 05:18 UTC baseline. Both runs produced the same
full-file hashes for each generator.

For each run create a fresh directory on the isolated mount. Call
`Cligen.run_multiple_year(31, cli_fname="wepp.cli", randseed=None)`
with the same donor. Use the original 5.3.2 route or a `RustBuild` scoped
to the verified release with mapped input off. Alternate order by pair.
Time the call with `perf_counter`, including the Rust release check, staging
and companion checks. Exclude interpreter startup, station construction,
subsequent `ClimateFile.as_dataframe()` readback and Rust `validate inp.yaml`.
Discard one warm-up per engine. Disk measurements count logical bytes of
every regular file in the warm-up directory, including retained attempts.

| Engine | Five elapsed times in ms | Median ms | Active CLI bytes | Total bytes | Files |
| --- | --- | ---: | ---: | ---: | ---: |
| Legacy | 115.935, 115.804, 115.918, 115.966, 115.822 | 115.918 | 804,779 | 818,500 | 4 |
| Rust | 376.528, 373.382, 371.959, 422.333, 373.083 | 373.382 | 804,792 | 2,565,276 | 10 |

All twelve parsed outputs contained 11,322 days. Hashing
`b"\n".join(cli_bytes.splitlines()[15:])` gave
`265f0ce44e05a3257579b8b0cb49dc01b5270bcec1bcc710e87f04a09c3b225f`
for every run. The first full-file hashes were
`a069cb61cb4b9579e9735720a6701930586e0ac6e1156118509971adb50a4ea5`
for legacy and
`6a28554a27a3dab173d447d58132997dff3d11772dc4b79fde4735eb29ad7827`
for Rust. Unlike the controlled [binary comparison](comparison.md), the
adapter preserves native invocation headers. Raw Rust output matched the
active copy byte for byte in this unscaled case. The observed ratios
(3.22 times elapsed and 3.13 times stored bytes) apply to this workflow
sample only. Mapped inputs, positive seeds, many hillslopes, project-level
receipts, network storage and deployment throughput need separate evidence.

## Native peak memory

After each timed sample, replay the same native invocation in another
empty worker-owned directory. For legacy, reuse the staged station and
`wepp.inp` on stdin with `cligen532 -iid106388.par`. For Rust, reuse
`station.par` and `inp.yaml` with `cligen run inp.yaml`. All ten replayed
climates matched their corresponding timed files byte for byte.

A small disposable C program compiled in the test image used `fork`,
`execv` and Linux `wait4` on the individual child, checked normal exit
with status zero and recorded `ru_maxrss` in KiB. The first harness
attempt lacked a resource header. After fixing that, execution from
`/tmp` was denied. Compiling the probe into the disposable image retained
the worker mount protections. No probe is installed by the production
Dockerfile.

| Native process | Five peak RSS readings in KiB | Median KiB | Maximum KiB |
| --- | --- | ---: | ---: |
| Legacy | 2688, 2688, 2688, 2688, 2688 | 2,688 | 2,688 |
| Rust | 20364, 20744, 20744, 20364, 20364 | 20,364 | 20,744 |

The Rust generator used 7.58 times the median peak memory in this sample.
The measurement excludes the Python worker, concurrent children and
the project pipeline. It cannot establish production capacity.
