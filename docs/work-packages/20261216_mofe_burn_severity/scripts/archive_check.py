"""Compare archived and live spatial inputs used in the study. Read-only on wepp1."""
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

def digest(stream):
    m = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1048576), b''):
        m.update(chunk)
    return m.hexdigest()

writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['runid','archive','member','archived_sha256','live_sha256','matches'])
for rid in sys.argv[1:]:
    p = Path('/geodata/wc1/runs') / rid[:2] / rid
    archive, = (p / 'archives').glob(f'{rid}.*.zip')
    with zipfile.ZipFile(archive) as z:
        original = json.loads(z.read('disturbed.nodb'))['py/state']['_disturbed_fn']
        for name in ['disturbed/' + original, 'watershed/hillslopes.parquet','disturbed/sbs_4class.tif','dem/topaz/SUBWTA.ARC','dem/topaz/SUBWTA.PRJ','watershed/mofe.tif','disturbed/baer.cropped.tif']:
            if name not in z.namelist() and not (p / name).exists():
                continue
            with z.open(name) as a, (p/name).open('rb') as b:
                ah, bh = digest(a), digest(b)
            writer.writerow([rid, archive.name, name, ah, bh, ah==bh])
