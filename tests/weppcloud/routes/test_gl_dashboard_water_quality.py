from pathlib import Path

import pytest

from wepppy.weppcloud.routes import gl_dashboard_water_quality as wq
from wepppy.weppcloud.routes._run_context import RunContext

pytestmark = pytest.mark.unit
DATASET = Path("wepp/output/interchange/H.wq.daily.parquet")


def publish(root):
    source = root / DATASET
    source.parent.mkdir(parents=True)
    source.touch()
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
