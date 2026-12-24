"""Read generated map files and exercise the subcatchments report fragment."""

from inspect import unwrap
from pathlib import Path
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from flask import Flask, abort
from werkzeug.exceptions import Forbidden
from lxml import html

from wepppy.weppcloud.routes.nodb_api import project_bp, watershed_bp
from wepppy.weppcloud.utils import helpers

pytestmark = pytest.mark.unit


@pytest.fixture
def project(tmp_path, monkeypatch):
    ws = SimpleNamespace(
        sub_n=4, chn_n=2, wsarea=1234, delineation_backend_is_taudem=False,
        edge_hillslopes=[11], subs_summary={}, multi_ofe=False, mofe_nsegments=None,
    )
    app = Flask(__name__, template_folder=str(Path(watershed_bp.__file__).parents[2] / "templates"))
    app.jinja_env.globals["unitizer_with_units"] = lambda value, unit: f"{value:g} {unit}"
    for module in (project_bp, watershed_bp):
        monkeypatch.setattr(module, "load_run_context", lambda *_: SimpleNamespace(active_root=tmp_path))
        monkeypatch.setattr(module.Watershed, "getInstance", lambda *_: ws)
        monkeypatch.setattr(module.Ron, "getInstance", lambda *_: SimpleNamespace(name="  "))
    with app.test_request_context("/"):
        yield ws


@pytest.mark.parametrize(("view", "attr"), [
    (project_bp.resources_netful_geojson, "netful_shp"),
    (project_bp.resources_subcatchments_geojson, "subwta_shp"),
    (watershed_bp.resources_channels_geojson, "channels_shp"),
])
def test_map_missing_then_visible(tmp_path, project, monkeypatch, view, attr):
    path = tmp_path / "layer.geojson"
    setattr(project, attr, str(path))
    monkeypatch.setattr(helpers, "authorize", lambda *_: abort(403))
    with pytest.raises(Forbidden):
        view("test", "cfg")
    monkeypatch.setattr(helpers, "authorize", lambda *_: None)
    response = view("test", "cfg")
    assert response.status_code == 404
    assert response.json["error"]["code"] == "delineation_map_unavailable"
    assert str(tmp_path) not in response.get_data(as_text=True)
    path.write_text('{"type":"FeatureCollection","features":[]}')
    result = view("test", "cfg")
    try:
        result.direct_passthrough = False
        assert result.json["features"] == []
        if attr != "netful_shp":
            assert result.json["name"] == "test"
    finally:
        result.close()
    if attr != "netful_shp":
        path.write_text("{")
        with pytest.raises(ValueError):
            unwrap(view)("test", "cfg")


def _render():
    return html.fromstring(unwrap(watershed_bp.query_watershed_summary)("test", "cfg"))


def _write(root, lengths, slopes):
    folder = root / "watershed"
    folder.mkdir()
    pq.write_table(pa.table({"topaz_id": [11, 12, 13, 21], "length": lengths, "slope_scalar": slopes}),
                   folder / "hillslopes.parquet")


def _rows(doc, table):
    return [[cell.text_content().strip() for cell in row] for row in
            doc.xpath(f'//table[caption[contains(., "{table}")]]/tbody/tr')]


def test_hillslope_panel_reads_parquet_and_actual_segments(project, tmp_path):
    _write(tmp_path, [100, 300, 301, 499], [0, 0.099, 0.1, 0.3])
    project.multi_ofe = True
    project.mofe_nsegments = {"11": 1, "12": 2, "13": 2, "21": 4, "99": 5}
    doc = _render()
    pane, = doc.xpath('//div[h4[text()="Hillslope Statistics"]]')
    assert "wc-summary-pane" in pane.classes
    assert [dd.text_content().strip() for dd in pane.xpath(".//dd")] == ["300 m", "300.5 m", "2"]
    assert _rows(doc, "slope (rise/run)") == [
        ["0.0 – <0.1", "2", "50.0%"], ["0.1 – <0.2", "1", "25.0%"], ["0.3 – <0.4", "1", "25.0%"]]
    assert _rows(doc, "OFE") == [["1", "1", "25.0%"], ["2", "2", "50.0%"], ["4", "1", "25.0%"]]
    assert "Number of Edge Hillslopes" in doc.text_content()


@pytest.mark.parametrize("enabled", [False, True])
def test_legacy_summary_and_stale_or_partial_segments(project, enabled):
    project.subs_summary = {"11": {"length": 300, "slope_scalar": 1.0}, "12": {"length": 0, "slope_scalar": 1.2}}
    project.sub_n = 2
    project.multi_ofe = enabled
    project.mofe_nsegments = {"11": 2} if enabled else {"11": 2, "12": 2}
    doc = _render()
    assert _rows(doc, "slope (rise/run)") == [["1.0 – <1.1", "1", "50.0%"], ["1.2 – <1.3", "1", "50.0%"]]
    assert not _rows(doc, "OFE")
    assert ("unavailable" in doc.text_content()) == enabled
    assert doc.xpath('//div[h4]//dd')[-1].text_content().strip() == "0"


@pytest.mark.parametrize("source", ["absent", "empty", "corrupt", "malformed"])
def test_optional_panel_does_not_break_summary(project, tmp_path, source):
    if source in ("empty", "corrupt"):
        path = tmp_path / "watershed" / "hillslopes.parquet"
        path.parent.mkdir()
        if source == "empty":
            pq.write_table(pa.table({"topaz_id": [], "length": [], "slope_scalar": []}), path)
        else:
            path.write_bytes(b"bad")
    if source == "malformed":
        project.subs_summary = {"11": {"length": float("nan"), "slope_scalar": -0.2}}
    doc = _render()
    assert "Hillslope Statistics" not in doc.text_content()
    assert "Hillslope Count" in doc.text_content()
    assert "1234 m^2" in doc.text_content()
    assert "Number of Edge Hillslopes" in doc.text_content()


def test_missing_wepp_state_preserves_length_and_slope(project, tmp_path, monkeypatch):
    _write(tmp_path, [100, 300, 301, 499], [0.0, 0.1, 0.2, 0.3])

    class MissingWepp:
        @property
        def multi_ofe(self):
            raise FileNotFoundError("wepp.nodb")

    ws = MissingWepp()
    vars(ws).update({k: v for k, v in vars(project).items() if k != "multi_ofe"})
    monkeypatch.setattr(watershed_bp.Watershed, "getInstance", lambda *_: ws)
    doc = _render()
    assert "Mean length" in doc.text_content()
    assert len(_rows(doc, "slope (rise/run)")) == 4
    assert "OFE count data are unavailable" in doc.text_content()


@pytest.mark.parametrize("invalid", [[True] * 4, [10, 20, None, 30], [10, 20, -1, 30]])
def test_invalid_lengths_preserve_complete_slope_distribution(project, tmp_path, invalid):
    _write(tmp_path, invalid, [0.0, 0.1, 0.2, 0.3])
    doc = _render()
    assert "Hillslope lengths are unavailable" in doc.text_content()
    assert "Mean length" not in doc.text_content()
    assert len(_rows(doc, "slope (rise/run)")) == 4


def test_nonfinite_slope_preserves_length_statistics(project, tmp_path):
    _write(tmp_path, [100, 300, 301, 499], [0.0, 0.1, float("nan"), 0.3])
    doc = _render()
    assert "Mean length" in doc.text_content()
    assert "Slope interval data are unavailable" in doc.text_content()
    assert not _rows(doc, "slope (rise/run)")
