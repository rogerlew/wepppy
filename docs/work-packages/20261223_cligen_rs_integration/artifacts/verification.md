# Local qualification and deployment boundary

[Test receipts](gates.md) · [Decisions](20261223_contract_decision.md) · [Runtime](runtime-check.md) · [Browser](browser.md) · [Seed differences](comparison.md) · [Mapped readback](mapped-probe.md)

## Scope

Checked the WEPPpy task tree above the standalone contract revision
`6c206371a449264fb144209873ec084b2bdb1999`. The review base is
`cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`. The operator authorized
local implementation. No deployment, production data changes or Forest
reader changes. All dates in this record are UTC on 2026-12-24.

## Station catalogs

The audit used the tracked Linux release, each file's original bytes and
the adapter's `_station_bytes`. It ran `cligen validate inp.yaml` on one
continuous year beginning at year 1 in a fresh directory per file.
This checks the station grammar. It does not simulate every station.
Each remaining refusal was also submitted to WEPPpy's `cligen532` in
continuous mode. All 49 exited 2 without output at the integer read.

| Directory under `wepppy/climates/cligen` | Examined | CRLF | Accepted | Refused by both |
| --- | ---: | ---: | ---: | ---: |
| `chile` | 1 | 1 | 1 | 0 |
| `au_par_files` | 7 | 0 | 0 | 7 |
| `tenerife_par_files` | 62 | 62 | 62 | 0 |
| `stations` | 2,642 | 0 | 2,642 | 0 |
| `2015_par_files` | 2,765 | 0 | 2,765 | 0 |
| `GHCN_Intl_Stations/all_years` | 12,704 | 0 | 12,662 | 42 |
| Total | 18,181 | 63 | 18,132 | 49 |

AU records shift the years field and GHCN station names spill into numeric
columns. Retain these failures. Do not synthesize year counts, truncate
numeric fields or substitute a station. Sixteen Tenerife files needed
ASCII labels in addition to LF. All sixteen also ran on legacy. The first
41 bytes are the display field under
[SPEC-PAR](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/docs/specifications/SPEC-PAR.md).
The station normalization test checks the bytes after this field.

To reproduce from the repository root, run the following Python in a
development environment with PyYAML. The loop reads local files only.

```python
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess, re, sys
sys.path.insert(0,'wepppy/climates/cligen')
from rust_adapter import _station_bytes
root=Path('wepppy/climates/cligen').resolve()
exe=root/'bin/cligen-rs-6.0.0/cligen'
def check(path):
    with TemporaryDirectory() as folder:
        wd=Path(folder)
        orig=path.read_bytes()
        (wd/'station.par').write_bytes(_station_bytes(orig))
        (wd/'inp.yaml').write_text('cligen_runspec: 1\nstation: {par: station.par}\nmode: continuous\nsimulation: {begin_year: 1, years: 1}\noutput: {cli: weather.cli}\n')
        p=subprocess.run([exe,'validate','inp.yaml'],cwd=wd,capture_output=True,timeout=10)
        if p.returncode:
            q=subprocess.run([root/'bin/cligen532','-istation.par'],cwd=wd,capture_output=True,timeout=5,input=b'5\n1\n1\nwepp.cli\nn\n\n')
            print(path.name, q.returncode,(wd/'wepp.cli').exists(),q.stderr.splitlines()[:3],flush=True)
        return (path.name, b'\r\n' in orig, re.sub(folder, '.', p.stderr.decode(errors="replace")) if p.returncode else "")
with ThreadPoolExecutor(6) as pool:
    for cat in ['chile','au_par_files','tenerife_par_files','stations','2015_par_files','GHCN_Intl_Stations/all_years']:
        lst=list(pool.map(check,sorted((root/cat).glob('*.[pP][aA][rR]'))))
        failed=[(n,e) for n,_,e in lst if e]
        print(cat,len(lst),sum(row[1] for row in lst),'failed',len(failed),failed[:2],Counter(e[:90] for n,e in failed).most_common(4),flush=True)
```

## Readback by route

The tests use the actual pinned program and local station catalogs. They
substitute local fixture weather and normals for network acquisition.
The worker and browser tests use temporary projects and replace external
services as described below. Route coverage is cumulative. A producer
test does not establish end-to-end acceptance of a live dataset.

| Route | Local evidence |
| --- | --- |
| Unchanged Fortran and Rust | Linux paired runs with burns omitted, 0, 17, 12345 and 99999. Native invocation timing, peak memory, disk and no-burn daily records in the worker image. |
| Omission and Vanilla | Builder snapshot, admitted FastAPI request, RQ SimpleWorker and Redis on a disposable socket. Actual executable, active hashes, prepared WEPP decks and fresh hillslope loss output. See [the four model cases](comparison.md#wepp-readback). |
| Modified PRISM, E-OBS and AGDC | Real project and station modifier with deterministic monthly acquisition. Automatic 12345, original station, LF input, active bytes and WEPP run with seasonal normals. |
| GridMET | Both policies through the queue, archive, restore and WEPP. Native precision and RH, active report, scalar scaling, hillslope revision, strict and silent-pass guard tests. An injected exhaustion count exercises the two decisions following a successful process. |
| Daymet including ObservedPRISM | Both policies at point and interpolated boundaries. Mapped projects ran WEPP for both modes. A spawned pool processes the watershed and a hill. 2019–2021 includes leap day. Mapped December 31, 2020 is unobserved. Check 1,096 simulation days, 1,095 measured days, wind, radiation, eligible months and MX factors. |
| PRISM 800 m | Mapped point project through WEPP, native-cell aliases, raw TD and typed 0.02 mm, rounded text and active-only dew point floor on both policies. |
| Future MACA and EDDE | Prepared PRN and actual Rust generation through WEPP on projects pinned to the Parquet policy. EDDE binds the executed digest and stricter supervision. The project-specific EDDE suites also cover staged scaling and restoration. |
| Imports | Existing upload and database paths retain their own authority. The attribution check rejects changed active bytes, failed or malformed receipts and imported modes. |

Review `tests/nodb/test_cligen_project.py`, `test_cligen_admission.py`,
`test_cligen_observed_producers.py` and `tests/climate/test_cligen_rust_*.py`.
The model tests compare `p1.cli` and `pw0.cli` with actual selected text
and run the hillslope using `wepp_260803`. They do not run a full watershed.
The queue test substitutes authentication, service discovery, status
messages and timestamp storage. It inspects the completed RQ job tree.
Browse and archive tests use existing fixture authorization and local
archive restore, with the release unavailable on historical readback.

## Regression findings

* The worker initially admitted a seed omitted by an old client without
  recording its effective value. A later change could alter replay. Store
  the parsed seed and both modes and reject drift before persistence.
* EDDE and historic PRISM controllers with no prior input length exposed
  an eager read of `input_years`. Continuous length validation now tolerates
  an absent field for modes that derive a length from their own dates.
* WEPP exited with signal 8 for all three modified stations using deliberately
  flat monthly minimum and maximum temperatures. Replacing only the
  artificial temperature normals with seasonal values produced successful
  hillslope runs. No production generator or numerical rule was changed
  for this fixture. The behavior with flat synthetic normals remains a
  test and modeling limitation.
* The historical reader now ignores a corrupt optional receipt even on a
  detached controller without a logger. It also checks completion, the
  effective route and the published digest. Replacing the v2 file header
  in the Parquet footer exercises the rejection path.
* An earlier test image had a symlink at `/workdir/weppcloud-wbt`. The
  terrain suite requires a physical path. A disposable derivative of the
  same base made that path a directory before the ordinary host bind.
  No changes to terrain code or production images. Concurrent validation
  also exposed a shared Redis fixture key based on a test basename. An
  overlapping gateway timeout run lost its lock. The final separate
  affected-domain run passed.

## Operational limits

* Positive burns advance different streams. Peak timing can affect runoff.
  No guarantee of cross-release scientific equivalence follows from the
  no-burn daily matches. Use the [seed contract](../../../ui-docs/contracts/climate-cligen-seed-contract.md).
* Release 6.0.0 can reject an observed series with repeated identical
  wet amounts. The quality validator reports that the mean exceeds the
  observed maximum. The EDDE regression retains the log and refuses
  publication. Do not disable quality checking, edit weather or substitute
  a successful legacy run. This is separate from retry exhaustion.
* Earlier recovered Fortran warnings are unavailable from Rust. Typed
  climate preserves trace rain and humidity. The report and WEPP use
  the prepared text. Regeneration retains raw files, failed attempts and
  diagnostics, so storage grows across retries and hillslopes.
* Shared unmanaged climate links cannot be regenerated in place with Rust.
  Managed project projections remain attached. Retain inherited results
  until the project owns an independent climate directory.

## Deployment boundary

Before rollout, use actual fleet images, registry flags, non-root UIDs,
groups, umask, shared mounts, clock and service authentication. Verify the
protected installation per [binary lifecycle](../../../binary-lifecycle.md).
Use ordinary and denied user sessions and repeat the project flow on
default and batch workers. Check every enabled source and spatial mode on
eligible real geometry, including MACA and EDDE, long series and multiple
hillslopes. Inspect real supplier calendars, alias maps, final model files,
watershed outputs, reports and archived recovery. Measure queue time, peak
memory and disk headroom. Check cross-service access to private attempt
directories and rehearse restart, supersession, rollback and withdrawal.
Preserve historical projects and retry only from validated state.
A disposable worker image and substituted weather cannot verify these
environment-specific conditions.
