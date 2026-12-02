"""The beta preset and generated project snapshot agree at NoDb initialization."""
from pathlib import Path
from importlib import import_module
from unittest.mock import Mock

import pytest

from wepppy.nodb.core import Landuse, Ron, Soils, Watershed, Wepp
from wepppy.nodb.mods.weppwq import WeppWq, management_owns_wq
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot


def test_palouse_snapshot_initializes_required_controllers(tmp_path, monkeypatch):
    # This test exercises snapshot configuration. Lease concurrency has separate Redis coverage.
    monkeypatch.setattr(import_module("wepppy.nodb.mods.omni.omni"), "RedisScopeLeaseFactory", lambda: lambda scope: Mock(spec=["assert_owned", "release"]))
    wd = str(tmp_path)
    candidate = resolve_preset_snapshot("palouse-agriculture", {}, source_revision="test")
    cfg, _ = materialize_preset_snapshot(tmp_path, candidate)
    ron = Ron(wd, cfg.name)
    assert {"omni", "treatments", "weppwq"} <= set(ron.mods)
    assert "disturbed" not in ron.mods
    assert not (Path(wd) / "disturbed.nodb").exists()
    assert management_owns_wq(WeppWq.for_run(wd))
    assert str(Watershed.getInstance(wd).delineation_backend.name).lower() == "wbt"
    assert Landuse.getInstance(wd).agriculture_treatments()["82"].endswith("Reference N")
    assert Wepp.getInstance(wd).wepp_bin == "wepp_261201_wqbeta2"
    assert Soils.getInstance(wd).ksflag == 1
    with ron.locked():
        ron._mods = [mod for mod in ron.mods if mod != "weppwq"]
    with pytest.raises(ValueError, match="require the WEPP-WQ module"):
        WeppWq.for_run(wd)
