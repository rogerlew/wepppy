"""POL-01 request shape, tracer identity and project setting selection."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from wepppy.nodb.core import pollutants
from wepp_runner.forest_release import RELEASE


pytestmark = pytest.mark.unit


def _panel():
    return {"enabled": True, "constituents": [{
        "example": "TP", "id": "TP", "name": "Total phosphorus as P",
        "surface_mg_l": 0.003, "lateral_mg_l": 0.004, "baseflow_mg_l": 0.005, "sediment_mg_kg": 1000,
    }]}


def test_pollutant_catalog_is_the_approved_revision():
    path = Path(__file__).parents[2] / "docs/work-packages/20261219_pollutants/artifacts/examples.json"
    assert pollutants.EXAMPLES == json.loads(path.read_text())
    assert pollutants.CATALOG_REVISION == 1


def test_disabled_draft_is_retained_and_validated_only_when_enabled():
    row = dict(_panel()["constituents"][0], example=None, name="", id="", surface_mg_l=None, sediment_mg_kg=-1)
    draft = dict(enabled=False, constituents=[row, row])
    assert pollutants.normalize(draft) == draft
    with pytest.raises(ValueError):
        pollutants.normalize(dict(draft, enabled=True))


@pytest.mark.parametrize("update", [
    {"enabled": [True]}, {"enabled": 1}, {"enabled": None}, {"constituents": {}},
    {"constituents": []}, {"constituents": [None]}, {"replace_spatial": True}, {"unknown": "file"},
])
def test_invalid_panel(update):
    with pytest.raises(ValueError):
        pollutants.normalize(dict(_panel(), **update))


@pytest.mark.parametrize("update", [
    {"id": []}, {"id": " "}, {"name": None}, {"name": "incorrect"}, {"example": "missing"},
    {"surface_mg_l": -1}, {"surface_mg_l": True}, {"surface_mg_l": 10**500},
    {"lateral_mg_l": [1]}, {"baseflow_mg_l": float("nan")}, {"sediment_mg_kg": float("inf")},
    {"path": "/tmp/a.toml"},
])
def test_invalid_row(update):
    panel = _panel()
    panel["constituents"][0].update(update)
    with pytest.raises(ValueError):
        pollutants.normalize(panel)


def test_singleton_duplicates_case_and_custom():
    panel = _panel()
    assert pollutants.normalize(panel) == panel
    panel["constituents"].append(deepcopy(panel["constituents"][0]))
    with pytest.raises(ValueError):
        pollutants.normalize(panel)
    panel["constituents"][1].update(example=None, id="tp", name='Custom "<name>"')
    assert pollutants.normalize(panel) == panel


def test_resolve_proposed_selection():
    wepp = SimpleNamespace(wepp_bin=RELEASE, run_wepp_ui=False)
    assert pollutants.resolve(wepp) == {"enabled": False, "constituents": []}
    with pytest.raises(ValueError, match="hourly"):
        pollutants.resolve(wepp, {"pollutants": _panel()})
    assert pollutants.resolve(wepp, {"pollutants": _panel(), "checkbox_hourly_seepage": True}) == _panel()
    wepp.pollutants = _panel()
    wepp.run_wepp_ui = True
    assert pollutants.resolve(wepp) == _panel()
    assert not pollutants.resolve(wepp, {"wepp_bin": "wepp_261210"})["enabled"]
    with pytest.raises(ValueError):
        pollutants.resolve(wepp, {"wepp_bin": "wepp_261210", "pollutants": _panel()})


@pytest.mark.parametrize("kind", ["scenarios", "contrasts"])
def test_omni_children_inherit_the_project_panel_and_cannot_override(kind, tmp_path):
    root = tmp_path / "batch" / "member"
    panel = _panel()
    wepp = SimpleNamespace(wepp_bin=RELEASE, run_wepp_ui=True, wd=str(root), pollutants=panel)
    assert pollutants.resolve(wepp, {"pollutants": panel}) == panel
    wepp.wd = str(root / "_pups" / "omni" / kind / "name")
    with pytest.raises(ValueError, match="parent project"):
        pollutants.resolve(wepp, {"pollutants": {"enabled": False, "constituents": []}})
    assert pollutants.resolve(wepp) == panel
