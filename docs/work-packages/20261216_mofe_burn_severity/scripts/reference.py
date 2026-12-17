"""Tabulate paired SBS classes on native hillslope grids and their geographic intersection."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from osgeo import gdal

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_PAM_ENABLED", "NO")
PAIRS = [
 ("Gate","ebon-singlet","suppressive-dove"),("Fish","neat-collodion","tweedy-coordinate"),
 ("Quartz","proof-carbonation","patrician-ambivalence"),("North Fork Quartz","poetic-crosier","carved-letter"),
 ("Lookout","uneasy-antinomian","tough-woodshed"),("Bull","elegant-footrace","horned-reference"),
 ("South Fork Bull Run","slashing-adenopathy","secretarial-paraphilia")]


def grid(ds):
    return (ds.RasterYSize,ds.RasterXSize,ds.GetGeoTransform(),ds.GetProjection())


def aligned(ds, target, dtype, empty):
    ny,nx,gt,wkt = target
    out=gdal.GetDriverByName("MEM").Create("",nx,ny,1,dtype)
    out.SetGeoTransform(gt)
    out.SetProjection(wkt)
    out.GetRasterBand(1).SetNoDataValue(empty)
    out.GetRasterBand(1).Fill(empty)
    gdal.ReprojectImage(ds,out,ds.GetProjection(),wkt,gdal.GRA_NearestNeighbour)
    return out.ReadAsArray()


def counts(arr):
    values,n = np.unique(arr,return_counts=True)
    return dict(zip(map(int,values),map(int,n)))


def groups(cols):
    arrays=np.ascontiguousarray(np.stack(cols,axis=1).astype(np.int32,copy=False))
    packed=arrays.view(np.dtype((np.void,4*len(cols)))).ravel()
    unique,counts_=np.unique(packed,return_counts=True)
    rows=unique.view(np.int32).reshape(-1,len(cols))
    return (list(map(int,row))+[int(n)] for row,n in zip(rows,counts_))


def extract(root, rid, multiple, target):
    p=root/rid[:2]/rid
    meta={}
    def source(rel):
        path=p/rel
        ds=gdal.Open(str(path))
        with path.open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        ny,nx,gt,wkt=grid(ds)
        meta[rel]=dict(sha256=digest,shape=[ny,nx],geotransform=gt,crs=wkt,nodata=ds.GetRasterBand(1).GetNoDataValue())
        return ds
    hills=source('dem/topaz/SUBWTA.ARC')
    native=grid(hills)
    sbs=source('disturbed/sbs_4class.tif')
    ofes=source('watershed/mofe.tif') if multiple else None
    state=json.loads((p/'disturbed.nodb').read_text())['py/state']
    original=source('disturbed/'+state['_disturbed_fn'])
    def layers(t):
        h=aligned(hills,t,gdal.GDT_Int32,-9999)
        h[(h<=0)|(~np.isin(h%10,[1,2,3]))]=0
        s=aligned(sbs,t,gdal.GDT_Byte,255)
        assert set(np.unique(s)) <= {0,1,2,3,255}
        o=aligned(ofes,t,gdal.GDT_Int32,-9999) if multiple else np.ones(h.shape,np.int32)
        codes=aligned(original,t,gdal.GDT_Int16,-9999)
        valid=np.where((codes>=1)&(codes<=4),codes-1,255).astype(np.uint8)
        return h,s,o,valid
    h,s,o,valid=layers(native)
    ok=h>0
    raw=aligned(source('disturbed/baer.cropped.tif'),native,gdal.GDT_Int32,-9999)
    meta["crop_vs_normalized_on_hills"]=list(groups([raw[ok],s[ok]]))
    meta['classification']={k:state.get(k) for k in ('_ct','_breaks','_nodata_vals','_disturbed_fn')}
    meta['ofe_counts_on_hills']=counts(o[ok])
    native_rows=list(groups([h[ok],o[ok],s[ok],valid[ok]]))
    values=(h,s,o,valid) if target is None or native==target else layers(target)
    return native,values,native_rows,meta


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    meta={}
    with gzip.open(args.out/'reference_native.csv.gz','wt') as nf, gzip.open(args.out/'reference_common.csv.gz','wt') as cf:
        nw,cw=csv.writer(nf),csv.writer(cf)
        nw.writerow(['runid','topaz','ofe','reference','source','pixels'])
        cw.writerow(['watershed','single_topaz','mofe_topaz','ofe','reference_single','reference_mofe','source_single','source_mofe','pixels'])
        for name,sid,mid in PAIRS:
            h1=gdal.Open(str(args.root/sid[:2]/sid/'dem/topaz/SUBWTA.ARC'))
            h2=gdal.Open(str(args.root/mid[:2]/mid/'dem/topaz/SUBWTA.ARC'))
            g1,g2=grid(h1),grid(h2)
            common_id,common_grid=min([(sid,g1),(mid,g2)],key=lambda item:abs(item[1][2][1]*item[1][2][5]))
            native,a,r1,m1=extract(args.root,sid,False,common_grid)
            other,b,r2,m2=extract(args.root,mid,True,common_grid)
            ok=(a[0]>0)&(b[0]>0)
            for rid,rows in [(sid,r1),(mid,r2)]:
                nw.writerows(([rid]+row for row in rows))
            cw.writerows(([name]+row for row in groups([a[0][ok],b[0][ok],b[2][ok],a[1][ok],b[1][ok],a[3][ok],b[3][ok]])))
            meta[name]=dict(single=m1,mofe=m2,single_id=sid,mofe_id=mid,intersection_pixels=int(ok.sum()),common_grid_id=common_id,common_pixel_m2=abs(common_grid[2][1]*common_grid[2][5]),single_pixels=sum(r[-1] for r in r1),mofe_pixels_native=sum(r[-1] for r in r2),reference_disagreements=int((a[1][ok]!=b[1][ok]).sum()),gdal=gdal.VersionInfo('--version'))
            (args.out/'reference_metadata.json').write_text(json.dumps(meta,indent=1)+'\n')
            print(name,meta[name]['intersection_pixels'],flush=True)
if __name__=='__main__':
    main()
