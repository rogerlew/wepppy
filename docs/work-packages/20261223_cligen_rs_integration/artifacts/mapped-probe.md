# Released Linux binary and mapped weather

2026-12-24 04:49 UTC. Ran the upstream
[A3 readback audit](https://github.com/rogerlew/cligen-rs/blob/6041eee/docs/work-packages/20261223-a3-observed-parquet/artifacts/verify.py)
with the verified v6.0.0 release in a temporary directory. WEPPpy's
Mt Wilson station was byte-identical to the audit donor. These are offline
fixtures. They establish binary behavior only. No live data collection,
WEPPpy adapter, project publication or model execution is implied.

| Fixture | Input humidity | Days / observed | Text SHA-256 prefix | v2 SHA-256 prefix |
| --- | --- | --- | --- | --- |
| GridMET | RH pair and TD | 366 / 366 | `7a029d4d4b2f` | `8a9d34894efd` |
| Renamed site | RH pair and TD | 366 / 366 | `a4f236899667` | `67e039542a93` |
| Daymet | TD | 365 / 365 | `de73e804cff1` | `600f5cb72100` |
| PRISM | TD | 365 / 365 | `04cbc642dc26` | `b3e50fd131ee` |
| Illustrative PRISM extension | VPD pair and TD | 365 / 365 | `3457400999cf` | `a8f57341d2a3` |
| Masked site | VP | 366 / 365 | `02f9b2ae63d1` | `6a0de08c06a8` |

The VP fixture masks **February 29**. Its forcing remains finite. January 1
has 0.02 mm in v2 and 0.0 mm in text, one typed wet day and zero text wet
days. Check both wet-day counts when validating a [mapped project](observed.md).
TD and VP inputs produce RH endpoints with `melodist_h4_v1` in the daily
output. The input method remains in provenance.

Standalone v2 header, data, raw text hash, supplied weather, donor and input
hashes, quality and provenance identity, humidity vectors and local schemas
passed. Nine invalid replacements preserved previous products. The
1900–2079 synthetic case had 65,744 observed days and two output row groups.

## Replay

Use the [comparison environment](comparison.md#reproduce) with the audited
CLIGEN checkout. Run from the WEPPpy root with PyArrow, NumPy and PyYAML.
The child `python` on PATH needs jsonschema and referencing. Locally the
parent was `/workdir/wepppy/.venv/bin/python` and child `/usr/bin/python`.
The only script substitution below selects the verified release in memory.

```python
import json, os, tempfile, zipfile
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import pyarrow.parquet as pq
import yaml

rs = Path(os.environ['CLIGEN_SOURCE'])
a3 = rs/'docs/work-packages/20261223-a3-observed-parquet/artifacts'
record = json.loads((rs/'release/records/v6.0.0.json').read_text())
t = record['inventory']['targets']['x86_64-unknown-linux-gnu']
archive = Path(os.environ['CLIGEN_ASSETS'])/t['archive']
assert sha256(archive.read_bytes()).hexdigest() == t['archive_sha256']
station = Path('wepppy/climates/cligen/2015_par_files/ca046006.par').resolve()
assert station.read_bytes() == (rs/'fixtures/mt-wilson-ca/ca046006.par').read_bytes()
for case, year, n, count in [('gridmet',2020,366,366), ('site',2020,366,366),
        ('daymet',2021,365,365), ('prism',2021,365,365),
        ('prism-vpd',2021,365,365), ('vp',2020,366,365)]:
    obs = yaml.safe_load((a3/(case+'.yaml')).read_text())['observed']
    tbl = pq.read_table(a3/'inputs'/obs['parquet'])
    dates = tbl[obs['columns']['date']].to_pylist()
    assert len(dates) == n
    assert all(str(d)[:10] == str(date(year,1,1)+timedelta(days=i)) for i,d in enumerate(dates))
    if 'source_observed' in obs['columns']:
        assert tbl[obs['columns']['source_observed']].to_pylist() == [i != 59 for i in range(n)]
    else:
        assert n == count
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'cligen'
    with zipfile.ZipFile(archive) as z:
        assert sha256(z.read('cligen.json')).hexdigest() == t['sidecar_sha256']
        exe.write_bytes(z.read('cligen'))
    assert sha256(exe.read_bytes()).hexdigest() == t['executable_sha256']
    exe.chmod(0o700)
    script = a3/'verify.py'
    src = script.read_text().replace('binary = root / "target/debug/cligen"', 'binary = exe')
    assert 'binary = exe' in src
    exec(compile(src, str(script), 'exec'), {'__file__': str(script), 'exe': exe})
```
