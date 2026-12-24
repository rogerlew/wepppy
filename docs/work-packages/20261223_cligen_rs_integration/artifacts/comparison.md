# Direct comparison of the two Linux generators

Ran 2026-12-24 04:32 UTC at WEPPpy `cfa40f838` with the verified
[Linux release](https://github.com/rogerlew/cligen-rs/releases/tag/v6.0.0).
The [record](https://github.com/rogerlew/cligen-rs/blob/6041eee/release/records/v6.0.0.json)
identifies source `92f7df115ce51232965d32b979edc354c723a3b5`.
WEPPpy `cligen532` SHA-256 is
`119ba1de5bc48757901224c8d6e91022a91bf255a45043a98579199e681aaddc`.
Both station files matched the corresponding Rust fixtures.

## Results

Counts are differing lines. Each pair gives complete-file SHA-256 prefixes,
Fortran then Rust. Files have 11,338 and 7,685 lines respectively including
15 headers. New Meadows has 11,322 daily rows and one whitespace trailer. Mt Wilson has 7,670 daily rows. The probe aligns the command echo with each exact invocation.
Omission and explicit zero produce different headers from each other.

| Burn | New Meadows, 31 generated years | Mt Wilson, observed PRN 1990–2010 |
| --- | --- | --- |
| Omitted | 0 · a069cb61cb4b / a069cb61cb4b | 0 · 234f6227b0b3 / 234f6227b0b3 |
| 0 | 0 · 28742de3ae0e / 28742de3ae0e | 0 · 3dedcadaea45 / 3dedcadaea45 |
| 17 | 2,292 · 78cd7fda5ec5 / 74fc0428e702 | 690 · 9b9af8343ae8 / dbc9de8c45cc |
| 12345 | 2,243 · 201fed3c5df8 / 014270c0a400 | 683 · c32da264c53f / 0055a8fbb1eb |
| 99999 | 2,256 · 962e5a483162 / 649cf5d9b716 | 686 · aecc1a94f14e / c1dddcc7ac24 |

At 17 the first divergence was relative time to peak on January 11 of
year 1 (0.04 vs 0.06) and January 1, 1990 (0.04 vs 0.08).
The [Rust burn loop](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/crates/cligen/src/cbk7.rs#L145-L175)
advances K1–K9. WEPPpy's variant also advances time-to-peak stream K10.
On 2026-12-24 at 04:48 UTC a field-by-field replay found exactly one
changed token per differing row across all six positive-burn comparisons.
Every change was field 6, relative time to peak. This is consistent with
the [documented K10 difference](../../../binary-lifecycle.md#cligen-seeds-and-storm-timing).
The 12345 row matters even without a user override. The modified PRISM,
E-OBS and AGDC wrappers pass the override through to `par_mod`, where
`None` selects 12345. The raw comparison uses unmodified stations.
It does not exercise those wrappers, observed guard behavior or WEPP.
Test each wrapper separately with its actual modified station and read
the generated daily fields, receipt and downstream model inputs.

For a separate native observed test see [mapped readback](mapped-probe.md).

## Reproduce

From WEPPpy with Python 3.12 set `CLIGEN_SOURCE` to the CLIGEN checkout at
`6041eee` and `CLIGEN_ASSETS` to a directory containing the published Linux
ZIP. These locate test inputs only. The fixed PRN SHA-256 is
`0b2b1c9cfd36b267d47d1f7aab58ce8f2795e051dd9ca24e4495390d373418ef`.
Its Gregorian axis from January 1, 1990 through December 31, 2010 has 7,670
ordered daily records including five leap days and no 9999 fields. No fill.

```python
import os
from pathlib import Path
from datetime import date, timedelta
from hashlib import sha256
import json, shutil, subprocess, tempfile, zipfile

root = Path('wepppy/climates/cligen').resolve()
rs = Path(os.environ['CLIGEN_SOURCE'])
legacy = root/'bin/cligen532'
digest = lambda p: sha256(p.read_bytes()).hexdigest()
assert digest(legacy) == json.loads(legacy.with_suffix('.json').read_text())['binary']['sha256']
record = json.loads((rs/'release/records/v6.0.0.json').read_text())
target = record['inventory']['targets']['x86_64-unknown-linux-gnu']
archive = Path(os.environ['CLIGEN_ASSETS'])/target['archive']
assert digest(archive) == target['archive_sha256']
prn = rs/'fixtures/mt-wilson-ca/ws.prn'
rows = [list(map(int,line.split())) for line in prn.read_text().splitlines()]
assert len(rows) == 7670 and all(len(x)==6 and x[:3] == [dt.month,dt.day,dt.year] and 9999 not in x[3:]
    for i,x in enumerate(rows) for dt in [date(1990,1,1)+timedelta(days=i)])
assert digest(prn) == '0b2b1c9cfd36b267d47d1f7aab58ce8f2795e051dd9ca24e4495390d373418ef'
for location, name in [('new-meadows-id','id106388.par'), ('mt-wilson-ca','ca046006.par')]:
    assert digest(root/'2015_par_files'/name) == digest(rs/'fixtures'/location/name)
with tempfile.TemporaryDirectory() as tmp:
    rust = Path(tmp)/'cligen'
    with zipfile.ZipFile(archive) as z:
        assert sha256(z.read('cligen.json')).hexdigest() == target['sidecar_sha256']
        rust.write_bytes(z.read('cligen'))
    assert digest(rust)==target['executable_sha256']
    rust.chmod(0o700)
    for par,mode in [('id106388.par','continuous'), ('ca046006.par','observed')]:
        for seed in [None,0,17,12345,99999]:
            flags = ['-i'+par]
            opts = '  begin_year: 1\n  years: 31'
            stdin = '5\n1\n31\nwepp.cli\nn\n\n'
            if mode == 'observed':
                flags.extend(['-Ows.prn','-owepp.cli','-t6','-I2'])
                opts = '  interpolation: fourier\nobserved:\n  prn: ws.prn'
                stdin = ''
            if seed is not None:
                flags.append(f'-r{seed}')
                opts += f'\nrng:\n  burn: {seed}'
            spec = (f'cligen_runspec: 1\nstation:\n  par: {par}\nmode: {mode}\nsimulation:\n'
                    f'{opts}\noutput:\n  cli: wepp.cli\n  command_echo: "{ " ".join(flags) }"\n')
            results = []
            for cmd in [[legacy,*flags],[rust,'run','inp.yaml']]:
                wd = Path(tmp)/f'{mode}-{seed}-{len(results)}'
                wd.mkdir()
                shutil.copy(root/'2015_par_files'/par,wd/par)
                if mode == 'observed':
                    shutil.copy(prn,wd/'ws.prn')
                (wd/'inp.yaml').write_text(spec)
                p = subprocess.run(cmd,cwd=wd,text=True,input=stdin,capture_output=True,timeout=30)
                assert p.returncode==0, (p.stderr,p.stdout[-350:])
                results.append((wd/'wepp.cli').read_bytes())
            a,b = results
            aa,bb = a.splitlines(), b.splitlines()
            assert len(aa)==len(bb)
            diff = [i for i,(l,r) in enumerate(zip(aa,bb),1) if l!=r]
            print(mode,seed,len(aa),a==b,len(diff),diff[:1],sha256(a).hexdigest()[:12],sha256(b).hexdigest()[:12])
            fields = [(aa[i-1].split(),bb[i-1].split()) for i in diff]
            assert all(len(l)==len(r) for l,r in fields)
            from collections import Counter
            print(Counter(j for l,r in fields for j,(x,y) in enumerate(zip(l,r),1) if x!=y))
            if diff and seed==17: print([v[diff[0]-1] for v in (aa,bb)])
```

## WEPP readback

On 2026-12-24 the four cases in
`tests/nodb/test_cligen_project.py::test_admitted_worker_rechecks_selection`
used a Builder snapshot, an admitted request and a disposable RQ
SimpleWorker with a saved override of 17. WEPPpy copied the selected
weather into both `p1.cli` and `pw0.cli` and ran the two-year hillslope
using `wepp_260803`. Results below come from the new `H1.loss.dat`.
Weather acquisition for the last two cases used the same synthetic
GridMET point for 2019 and 2020. The first two used the Leaburg donor
in continuous mode. Do not compare continuous and observed as if
they were two versions of the same forcing.

| Case | Prepared CLI SHA-256 prefix | Loss file SHA-256 prefix | Mean annual rainfall runoff (mm) |
| --- | --- | --- | ---: |
| Omitted selection, legacy continuous | `7c8b5bb17d98` | `04d4b89fc4b5` | 296.42 |
| Rust continuous | `16f4499a89fb` | `d9a2712c5cc2` | 296.42 |
| Rust PRN | `51c6bedac5e5` | `2b42b0c83379` | 0.05 |
| Rust mapped | `893afa9a8842` | `9ea06573c149` | 0.06 |

The continuous pair each produced 58 rain runoff events. WEPP reported
average soil loss over net detachment areas of 0.005 and 0.004 kg/m²,
respectively. The printed differences show that retaining the same
burn count does not guarantee identical model results. The observed
pair tests two forcing policies and includes differences in precision
and weather handling. It does not isolate humidity as a cause. These
short fixtures establish behavior only. They cannot rank methods or
estimate a typical impact.
