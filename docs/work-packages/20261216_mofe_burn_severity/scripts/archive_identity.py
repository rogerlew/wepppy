"""Compare archived map artifacts with current project files by SHA-256."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

path = Path(sys.argv[1])
root = path.parent.parent
with zipfile.ZipFile(path) as archive:
    names = [n for n in archive.namelist() if
             n in ("dem/topaz/SUBWTA.ARC", "watershed/mofe.tif", "watershed/hillslopes.parquet") or
             n.startswith("disturbed/") and n.lower().endswith(".tif")]
    records = []
    for name in names:
        source = hashlib.sha256(archive.read(name)).hexdigest()
        dest = hashlib.sha256((root / name).read_bytes()).hexdigest() if (root/name).is_file() else None
        records.append(dict(path=name, archived_sha256=source, current_sha256=dest, identical=source==dest))
    print(json.dumps(dict(runid=root.name, archive=path.name, files=records)))
