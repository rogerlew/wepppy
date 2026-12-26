"""Run explicitly with pytest on Forest using the January archive, in scratch."""
from datetime import date
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess

import numpy as np

from wepppy.nodb.core import Climate, Watershed, Wepp, climate_build_helpers
import wepppyo3.climate.cli_revision_rust as native


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rows(path):
    data = [line.split() for line in path.read_text().splitlines()[15:] if line.strip()]
    assert len(data) == 3652 and all(len(row) == 13 for row in data)
    return data


def test_replay(tmp_path, monkeypatch):
    archive = Path("/wc1/runs/am/amateurish-regimentation")
    source = archive / "climate/id105708.cli"
    assert digest(source) == "6a6655fce9d989fa2413827f5f500b56eb186c68a90a4a526d82004888708cc8"
    assert digest(archive / "climate/_143.cli") == digest(archive / "wepp/runs/p25.cli") == (
        "b111e25b572dd2ce58bcbed008f830307276f53588d27c692b8a980d773afa69"
    )
    original = rows(source)
    assert all(float(r[7]) >= float(r[8]) for r in original)
    print("Installed extension", native.__file__, digest(Path(native.__file__)))

    for path in archive.glob("*.nodb"):
        (tmp_path / path.name).write_text(path.read_text().replace(str(archive), str(tmp_path)))
    shutil.copytree(archive / "watershed", tmp_path / "watershed")
    climate_dir = tmp_path / "climate"
    climate_dir.mkdir()
    shutil.copy(source, climate_dir)

    # Freeze only acquisition. Sample the archived GeoTIFFs with the real reader.
    def archived_tiles(climate, map_obj, *paths):
        for path in paths:
            shutil.copy(archive / "climate" / Path(path).name, path)

    monkeypatch.setattr(climate_build_helpers, "_retrieve_prism_revision_tiles", archived_tiles)
    wd = str(tmp_path)
    climate = Climate.getInstance(wd)
    assert climate.wd == wd
    climate._prism_revision()
    translator = Watershed.getInstance(wd).translator_factory()
    runs = tmp_path / "wepp/runs"
    runs.mkdir(parents=True, exist_ok=True)
    output = tmp_path / "wepp/output"
    output.mkdir(exist_ok=True)
    Wepp.getInstance(wd)._prep_climates(translator)
    assert translator.wepp(top=143) == 25 and climate.sub_cli_fns["143"] == "_143.cli"
    assert len(climate.sub_cli_fns) == 61
    reloaded = Climate.load_detached(wd)
    assert reloaded.sub_cli_fns == climate.sub_cli_fns
    assert reloaded.sub_par_fns == climate.sub_par_fns
    affected = {}
    for top, name in climate.sub_cli_fns.items():
        prepared = runs / f"p{translator.wepp(top=int(top))}.cli"
        assert digest(climate_dir / name) == digest(prepared)
        before, after = rows(archive / "climate" / name), rows(prepared)
        changed = []
        for src, old, new in zip(original, before, after, strict=True):
            assert src[:3] == old[:3] == new[:3]
            assert old[:7] == new[:7] and old[9:] == new[9:]
            assert float(new[7]) >= float(new[8])
            if float(old[7]) < float(old[8]):
                assert new[7] == new[8]
                changed.append((new[:3], old[7:9], new[7:9]))
            else:
                assert old[7:9] == new[7:9]
        if changed:
            affected[top] = len(changed)
        if name == "_143.cli":
            print("Hillslope 25", changed, digest(prepared))
            assert len(changed) == 4
            assert digest(prepared) == "a9f0f5bd88ecc3dfd12672e87d4a9fae0065f417b2feac7d98af130386a449e8"
    print("Affected hillslopes", affected, "total", sum(affected.values()))

    for ext in ("run", "man", "slp", "sol"):
        shutil.copy(archive / f"wepp/runs/p25.{ext}", runs)
    binary = Path("wepp_runner/bin/wepp_dcc52a6").resolve()
    result = subprocess.run([binary], cwd=runs, input=(runs / "p25.run").read_bytes(),
                            capture_output=True, timeout=180, check=True)
    assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in result.stdout
    water = output / "H25.wat.dat"
    data = np.array([list(map(float, fields)) for line in water.read_text().splitlines()
                     if len(fields := line.split()) == 20 and fields[0].isdigit()])
    assert data.shape == (3652, 20) and np.isfinite(data).all()
    daily = rows(runs / "p25.cli")
    dates = [date(*map(int, r[2::-1])) for r in daily]
    np.testing.assert_array_equal(data[:, 1:3], [(d.timetuple().tm_yday, d.year) for d in dates])
    np.testing.assert_allclose(data[:, 3], [float(r[3]) for r in daily], atol=.011, rtol=0)
    print("WEPP", digest(binary), "water", digest(water), data.shape)
