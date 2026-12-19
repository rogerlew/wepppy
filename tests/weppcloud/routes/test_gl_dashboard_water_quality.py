from pathlib import Path

import pytest
import pyarrow as pa
import pyarrow.parquet as pq

from wepppy.weppcloud.routes import gl_dashboard_water_quality as wq
from wepppy.weppcloud.routes._run_context import RunContext

pytestmark = pytest.mark.unit
DATASET = Path("wepp/output/interchange/H.wq.daily.parquet")


def publish(root):
    source = root / DATASET
    source.parent.mkdir(parents=True)
    pq.write_table(pa.table({key: [1] for key in (
        "wepp_id", "date", "ofe_id", "soil_layer", "ofe_length", "ofe_width")}), source)
    return source


def test_optional_local_chemistry(tmp_path):
    scenario = "_pups/omni/scenarios/wheat"
    neighbor = "_pups/omni/scenarios/barley"
    opts = [{"path": scenario}, {"path": neighbor}]
    ctx = RunContext("project", "cfg", tmp_path, tmp_path, None, None)
    assert wq.water_quality_targets(ctx, opts, "baseline") == []
    child_file = publish(tmp_path / scenario)
    assert wq.water_quality_targets(ctx, opts, "baseline") == [scenario]
    assert wq.water_quality_targets(ctx, opts, "roads") == []
    base_file = publish(tmp_path)
    child_file.unlink()
    child_file.symlink_to(base_file)
    (tmp_path / neighbor).symlink_to(tmp_path / scenario, target_is_directory=True)
    assert wq.water_quality_targets(ctx, opts, "baseline") == [""]


def test_direct_child_must_match_requested_location(tmp_path, monkeypatch):
    actual = tmp_path / "_pups/omni/scenarios/wheat"
    alias = actual.parent / "barley"
    publish(actual)
    alias.symlink_to(actual, target_is_directory=True)
    ctx = RunContext("p", "cfg", tmp_path, actual, actual, "omni/scenarios/barley")
    assert wq.water_quality_targets(ctx, [], "baseline") == []
    grouped = RunContext("p;;omni;;wheat", "cfg", actual, actual, None, None)
    monkeypatch.setattr(wq, "get_wd", lambda *args, **kwargs: str(actual))
    assert wq.water_quality_targets(grouped, [], "baseline") == [""]
    monkeypatch.setattr(wq, "get_wd", lambda *args, **kwargs: str(alias))
    assert wq.water_quality_targets(grouped, [], "baseline") == []


def test_optional_unreadable_target_preserves_others(tmp_path, monkeypatch):
    child = "_pups/omni/scenarios/barley"
    publish(tmp_path / child)
    ctx = RunContext("project", "cfg", tmp_path, tmp_path, None, None)
    original = Path.is_file

    def inspect(path):
        if path == tmp_path / DATASET:
            raise PermissionError("unreadable")
        return original(path)

    monkeypatch.setattr(Path, "is_file", inspect)
    assert wq.water_quality_targets(ctx, [{"path": child}], "baseline") == [child]


def test_native_chemistry_requires_version_and_exposes_available_measures(tmp_path):
    ctx = RunContext("project", "cfg", tmp_path, tmp_path, None, None)
    source = publish(tmp_path)
    native = {}
    table = pa.table(dict(wepp_id=[1], date=[1], level=["hillslope"], area_ha=[2.0], runoff_p=[0.0]))
    pq.write_table(table, source)
    assert wq.water_quality_targets(ctx, [], "baseline", native=native) == []
    pq.write_table(table.replace_schema_metadata(
        {"wq_schema": "wepp-forest-wq-daily-v2", "schema_version": "2"}), source)
    assert wq.water_quality_targets(ctx, [], "baseline", native=native) == [""]
    assert native == {"": ["runoff_p"]}
    source.write_bytes(b"corrupt")
    assert wq.water_quality_targets(ctx, [], "baseline", native=native) == []
