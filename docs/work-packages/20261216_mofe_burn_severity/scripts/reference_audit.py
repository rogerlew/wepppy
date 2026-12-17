"""Audit original SBS codes and archive provenance. Run alongside reference.py."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from osgeo import gdal

from reference import PAIRS, counts


def main(root):
    records={}
    for _,*ids in PAIRS:
        for rid in ids:
            p=root/rid[:2]/rid
            state=json.loads((p/'disturbed.nodb').read_text())['py/state']
            name='disturbed/'+state['_disturbed_fn']
            ds=gdal.Open(str(p/name))
            band=ds.GetRasterBand(1)
            hist=counts(band.ReadAsArray())
            palette=band.GetColorTable()
            record=dict(source=name,histogram=hist,nodata=band.GetNoDataValue(),categories=band.GetCategoryNames(),
                        colors={k:palette.GetColorEntry(k) for k in hist} if palette else None,archives={})
            for archive in sorted((p/'archives').glob('*.zip')):
                with zipfile.ZipFile(archive) as z:
                    checks={}
                    for member in [name,'disturbed/sbs_4class.tif','dem/topaz/SUBWTA.ARC','watershed/mofe.tif']:
                        if member in z.namelist():
                            with z.open(member) as f:
                                checks[member]=hashlib.file_digest(f,'sha256').hexdigest()
                    record['archives'][archive.name]=checks
            records[rid]=record
    print(json.dumps(records,indent=1))


if __name__=='__main__':
    main(Path(sys.argv[1]))
