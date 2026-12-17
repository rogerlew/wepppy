"""Extract represented burn severity, in uphill-to-downhill OFE order, from a retained run archive."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pyarrow.parquet as pq


def records(archive):
    with zipfile.ZipFile(archive) as z:
        geom = pq.read_table(io.BytesIO(z.read("watershed/hillslopes.parquet"))).to_pylist()
        land = json.loads(z.read("landuse.nodb"))["py/state"]
        for h in sorted(geom, key=lambda x: x["wepp_id"]):
            n = h["wepp_id"]
            stem = f"wepp/runs/p{n}"
            run = z.read(stem + ".run").decode().splitlines()
            assert f"p{n}.sol" in run and f"p{n}.slp" in run
            soil = z.read(stem + ".sol")
            slope = z.read(stem + ".slp")
            slines = [s.strip() for s in slope.decode().splitlines() if s.strip() and not s.startswith("#")]
            count = int(slines[1])
            lens = [float(slines[3+2*i].split()[1]) for i in range(count)]
            width = float(slines[2].split()[1])
            data = soil.decode(errors="strict")
            labels = re.findall(r"^# luse -> (.+)$", data, re.M)
            if not labels:
                labels = [re.sub(r"^[^-]+-[^-]+-", "", name) for name in
                          re.findall(r"^# .*/soils/([^/\n]+)\.sol\s*$", data, re.M)]
            hill = str(h["topaz_id"])
            ids = land["domlc_mofe_d"]
            keys = [ids[hill][str(i)] for i in range(1,count+1)] if ids else [land["domlc_d"][hill]]
            mans = [land["managements"][str(k)] for k in keys]
            mlabels = [m.get("disturbed_class") or m["desc"] for m in mans]
            origin = "soil"
            if not labels and count == 1:
                labels = mlabels
                origin = "management"
            assert len(labels) == count == len(mlabels), (archive.name,n,count,labels)
            for i,(label,length) in enumerate(zip(labels,lens),1):
                label = label.strip()
                match = re.search(r"\b(low|moderate|high) sev fire\b",label)
                if not match and ('fire' in label or 'sev' in label):
                    raise ValueError(label)
                severity = match[1] if match else 'unburned'
                yield (n,h["topaz_id"],h["area"],i,count,label,severity,length,width,length/sum(lens),
                       hashlib.sha256(soil).hexdigest(),hashlib.sha256(slope).hexdigest(), origin, mlabels[i-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout)
    writer.writerow("wepp_id topaz_id hill_area_m2 ofe num_ofes soil_label severity length_m width_m length_fraction soil_sha256 slope_sha256 label_source management_label".split())
    writer.writerows(records(args.archive))


if __name__ == "__main__":
    main()
