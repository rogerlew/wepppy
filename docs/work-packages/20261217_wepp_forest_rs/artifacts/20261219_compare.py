import hashlib, json, subprocess, shutil, sys, tarfile, tempfile
from pathlib import Path
import pyarrow.parquet as pq

base = Path(sys.argv[1])
binary = Path(sys.argv[2]).resolve()
files = {}
for wd in sys.argv[3:]:
    project = Path(wd)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        runs = work / 'runs'
        shutil.copytree(project/'runs', runs)
        (runs/'p1.wq.csv').unlink(missing_ok=True)
        commands = [
            [str(binary)+'_hill', 'hillslopes', '../output', 'p1.run.toml', '--threads', '2', '--progress-json'],
            [binary, 'watershed', 'pw0.run.toml', '../output', '--threads', '2'],
            [binary, 'totalwatsed3', '../output', '--progress-json'],
        ]
        for command in commands:
            subprocess.run(command, cwd=runs, check=True, capture_output=True)
        outputs = [p.relative_to(work) for p in (work/'output').rglob('*') if p.is_file()]
        assert len(outputs) == 25 + (runs/'p1.wq').exists()
        for path in outputs:
            assert (work/path).read_bytes() == (project/path).read_bytes(), path
        if (runs/'p1.wq').exists():
            assert (runs/'p1.wq.csv').read_bytes() == (project/'runs/p1.wq.csv').read_bytes()
        inventory = {}
        with tarfile.open(work/'archive.tar','w') as archive:
            archive.add(project, arcname='wepp')
        with tarfile.open(work/'archive.tar') as archive:
            archive.extractall(work/'restored', filter='data')
        for path in sorted(project.rglob('*')):
            if not path.is_file():
                continue
            name = path.relative_to(project)
            assert (work/'restored/wepp'/name).read_bytes() == path.read_bytes()
            if name.parts[0] in ('output','runs') or name.name == 'forest-generation.json':
                item = {'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                if path.suffix == '.parquet':
                    item['rows'] = pq.ParquetFile(path).metadata.num_rows
                inventory[str(name)] = item
        files[project.name] = inventory
        print(project.name, len(outputs), len(inventory), inventory['output/interchange/H.reporting.json'])
(base/'inventory.json').write_text(json.dumps(files,indent=2,sort_keys=True)+'\n')
