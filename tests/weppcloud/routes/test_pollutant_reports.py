"""POL-01. Real Parquet projections and the authenticated read boundary."""
from types import SimpleNamespace

from flask import Flask, abort
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from wepppy.weppcloud.routes.nodb_api import pollutants, wepp_bp
from wepppy.weppcloud.utils import helpers

pytestmark = pytest.mark.unit
KEY = "custom' <P> λ"
BASE = "/runs/project/cfg/query/wepp/pollutants/"


@pytest.fixture()
def data(tmp_path):
    tables = {key: tmp_path / f"{key}.parquet" for key in ("outlet", "hill", "channel")}
    ids = (KEY, "TP")
    constituents = [dict(id=k, name=k) for k in ids]
    days, channels = [], []
    for key in ids:
        for year, n in ((2000, 366), (2001, 365)):
            wet = key == KEY and year == 2000
            channels.append(dict(wepp_id=3, year=year, constituent_id=key, total_kg=3 if wet else 0,
                                 hillslope_sediment_change_kg=4 if wet else -1))
            for julian in range(1, n + 1):
                event = wet and julian == 60
                days.append(dict(year=year, julian=julian, constituent_id=key, total_kg=3 if event else 0,
                                 dissolved_kg=1 if event else 0, particulate_kg=2 if event else 0,
                                 total_mg_l=6 if event else None, dissolved_mg_l=2 if event else None))
    pq.write_table(pa.Table.from_pylist(days), tables["outlet"])
    pq.write_table(pa.Table.from_pylist(channels), tables["channel"])
    watershed = tmp_path / "watershed"
    watershed.mkdir()
    pq.write_table(pa.table({"wepp_id": [3], "topaz_id": [24], "chn_enum": [1]}), watershed / "channels.parquet")
    return dict(generation="abc", years=[2000, 2001], constituents=constituents, tables=tables, spatial=False)


def test_summary_includes_dry_year_and_day_gaps(data):
    assert pollutants.summary(data) == {KEY: (1, 2, 3), "TP": (0, 0, 0)}
    rows = pollutants.daily(data, KEY, "concentration")
    assert len(rows) == 731
    assert rows[0] == (2000, 1, None, None)
    assert rows[59] == (2000, 60, 6, 2)
    assert pollutants.daily(data, KEY, "delivery")[59] == (2000, 60, 3, 1, 2)


@pytest.mark.parametrize("stat,expected", [("mean", 1.5), ("sd", 3 / 2**0.5), ("p90", 3), ("cv", 100 * 2**0.5)])
def test_reach_by_wepp_id_and_year(data, tmp_path, stat, expected):
    query = dict(mode="channel", measure="total_kg", year="all", statistic=stat)
    assert pollutants.annual(data, KEY, tmp_path, query) == [(24, 3, pytest.approx(expected))]
    assert pollutants.annual(data, KEY, tmp_path, dict(query, year="2001", statistic="mean")) == [(24, 3, 0)]
    assert pollutants.annual(data, KEY, tmp_path, dict(query, measure="hillslope_sediment_change_kg",
                                                        statistic="mean")) == [(24, 3, 1.5)]
    with pytest.raises(ValueError):
        pollutants.annual(data, KEY, tmp_path, dict(query, measure="hillslope_sediment_change_kg", statistic="cv"))


def test_selection_and_access(data, tmp_path, monkeypatch):
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_error_handler(403, lambda error: error)
    app.register_blueprint(wepp_bp.wepp_bp)
    monkeypatch.setattr(wepp_bp, "get_wd", lambda runid: str(tmp_path))
    monkeypatch.setattr(wepp_bp, "load_run_context", lambda *a, **k: SimpleNamespace(active_root=tmp_path))
    monkeypatch.setattr(helpers, "authorize", lambda *a, **k: abort(403))
    monkeypatch.setattr(pollutants, "publication", lambda *a: data)
    args = dict(mode="delivery", id=KEY, generation="abc")
    with app.test_client() as client:
        assert client.get(BASE, query_string=args).status_code == 403
        monkeypatch.setattr(helpers, "authorize", lambda *a, **k: None)
        resp = client.get(BASE, query_string=args)
        assert resp.status_code == 200 and resp.get_json()["rows"][59] == [2000, 60, 3, 1, 2]
        assert "no-store" in resp.headers["Cache-Control"]
        for extra in (dict(mode="other"), dict(id="unknown"), dict(output_scope="roads"),
                      dict(output_scope="other"), dict(mode="channel", measure="total_kg; drop")):
            assert client.get(BASE, query_string={**args, **extra}).status_code == 400
        assert client.get(BASE, query_string=dict(args, generation="prior")).status_code == 409
        monkeypatch.setattr(pollutants, "publication", lambda *a: None)
        assert client.get(BASE, query_string=args).status_code == 404


def test_report_renders_snapshot_labels_and_period(data, tmp_path, monkeypatch):
    from pathlib import Path
    from jinja2 import ChoiceLoader, DictLoader, FileSystemLoader

    app = Flask(__name__)
    app.register_blueprint(wepp_bp.wepp_bp)
    app.jinja_loader = ChoiceLoader([
        DictLoader({"reports/_base_report.htm": '{% block head_extras %}<script src="/static/js/controllers-gl.js" defer></script>{% endblock %}'
                    "{% block report_content %}{% endblock %}"}),
        FileSystemLoader(Path(wepp_bp.__file__).parents[2] / "templates"),
    ])
    app.jinja_env.globals.update(url_for_run=helpers.url_for_run, static_url=lambda p: "/static/" + p)
    monkeypatch.setattr(helpers, "authorize", lambda *a, **k: None)
    monkeypatch.setattr(wepp_bp, "load_run_context", lambda *a, **k: SimpleNamespace(active_root=tmp_path))
    monkeypatch.setattr(wepp_bp.Ron, "getInstance", lambda wd: object())
    monkeypatch.setattr(wepp_bp, "RonViewModel", lambda ron: ron)
    monkeypatch.setattr(wepp_bp, "resolve_unitizer_presentation", lambda wd: {})
    monkeypatch.setattr(pollutants, "publication", lambda *a: data)
    data["constituents"][0]["example"] = "PO4_P"
    data["constituents"][1]["example"] = "TP"
    with app.test_client() as client:
        html = client.get(BASE.replace("/query/", "/report/")).get_data(as_text=True)
    assert html.index("controllers-gl.js") < html.index("pollutant-report.js")
    assert "&lt;P&gt;" in html and "<P>" not in html
    assert "Do not add" in html and "2000–2001" in html
    from bs4 import BeautifulSoup

    report = BeautifulSoup(html, "html.parser")
    values = report.select("tbody tr:first-child td")
    assert [cell.get_text() for cell in values] == ["0.5", "1", "1.5", "1", "2", "3"]
    assert [cell["data-pollutant-unit"] for cell in values] == ["kg/yr"] * 3 + ["kg"] * 3
    assert [float(cell["data-value"]) for cell in values] == [0.5, 1, 1.5, 1, 2, 3]


@pytest.mark.parametrize("project", ["scenarios/one", "contrasts/1"])
def test_invalidation_applies_to_parent_and_child_without_child_timestamps(data, tmp_path, monkeypatch, project):
    child = tmp_path / "_pups/omni" / project
    child.mkdir(parents=True)
    timestamps = {}
    prep = SimpleNamespace(run_id="project", redis=SimpleNamespace(hget=lambda _, key: timestamps.get(key)))

    def parent_only(wd):
        assert wd == str(tmp_path)
        return prep

    monkeypatch.setattr(pollutants.RedisPrep, "tryGetInstance", parent_only)
    monkeypatch.setattr(pollutants, "current", lambda wd: data)
    assert pollutants.publication(child) is data
    builds = ("timestamps:build_landuse", "timestamps:build_soils", "timestamps:build_climate")
    for key in builds:
        timestamps[key] = 10
        assert pollutants.publication(child) is None
        timestamps.clear()
    timestamps.update(dict.fromkeys(builds, 10))
    timestamps["timestamps:run_wepp_watershed"] = 20
    for root in (tmp_path, child):
        assert pollutants.publication(root) is data
    timestamps["timestamps:build_landuse"] = 30
    for root in (tmp_path, child):
        assert pollutants.publication(root) is None
    # WEPP admission clears completion before the replacement run finishes.
    del timestamps["timestamps:run_wepp_watershed"]
    for root in (tmp_path, child):
        assert pollutants.publication(root) is None
    timestamps["timestamps:run_wepp"] = 40
    assert pollutants.publication(child) is data

    def failed_history_read(_, field):
        if field == "timestamps:build_climate":
            raise pollutants.RedisError("Could not check upstream timestamps")
        return None

    prep.redis.hget = failed_history_read
    assert pollutants.publication(child) is None


def test_map_scope_includes_only_real_children_with_their_own_urls(data, tmp_path, monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(wepp_bp.wepp_bp)
    ctx = SimpleNamespace(active_root=tmp_path, run_root=tmp_path, runid="project", config="cfg")
    child = "_pups/omni/scenarios/one"
    contrast = "_pups/omni/contrasts/1"
    for path in (child, contrast):
        (tmp_path / path).mkdir(parents=True)
    alias = "_pups/omni/scenarios/alias"
    (tmp_path / alias).symlink_to(tmp_path / child)
    scenarios = [{"path": path} for path in (child, alias, "../bad")]
    contrasts = [{"path": contrast}]
    monkeypatch.setattr(pollutants, "publication", lambda wd: data if wd != tmp_path else None)
    with app.test_request_context():
        targets = pollutants.map_targets(ctx, scenarios, contrasts, "baseline")
        assert set(targets) == {child, contrast}
        assert "project;;omni;;one" in targets[child]["url"]
        assert "project;;omni-contrast;;1" in targets[contrast]["report"]
        assert pollutants.map_targets(ctx, scenarios, contrasts, "roads") == {}
        ctx.active_root = tmp_path / child
        ctx.pup_relpath = "omni/scenarios/alias"
        assert pollutants.active(ctx) is None


def test_hill_annual_suppression_and_parent_mapping(data, tmp_path):
    child = tmp_path / "_pups/omni/contrasts/1"
    child.mkdir(parents=True)
    pq.write_table(pa.table({"wepp_id": [1, 2, 3], "topaz_id": [23, 21, 22]}),
                   tmp_path / "watershed/hillslopes.parquet")
    pq.write_table(pa.table({
        "constituent_id": [KEY] * 5 + ["TP"],
        "year": [2000, 2001, 2000, 2001, 2000, 2001],
        "wepp_id": [1, 1, 2, 2, 3, 3], "yield_kg_ha": [0, 0, 1, 3, 9, 1],
    }), data["tables"]["hill"])
    query = dict(mode="hill", measure="yield_kg_ha", year="all", statistic="cv")
    assert sorted(pollutants.annual(data, KEY, child, query)) == [
        (21, 2, pytest.approx(50 * 2**0.5)), (23, 1, None)]
    one_year = dict(data, years=[2001])
    assert sorted(pollutants.annual(one_year, KEY, child, dict(query, statistic="sd"))) == [
        (21, 2, None), (23, 1, None)]
    with pytest.raises(ValueError):
        pollutants.annual(data, KEY, child, dict(query, year="2000"))


def test_replacement_during_read_withholds_rows(data, tmp_path, monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(wepp_bp.wepp_bp)
    monkeypatch.setattr(helpers, "authorize", lambda *a, **k: None)
    monkeypatch.setattr(wepp_bp, "load_run_context", lambda *a, **k: SimpleNamespace(active_root=tmp_path))
    publications = iter([data, dict(data, generation="next")])
    monkeypatch.setattr(pollutants, "publication", lambda wd: next(publications))
    with app.test_client() as client:
        response = client.get(BASE, query_string=dict(mode="delivery", id=KEY, generation="abc"))
        assert response.status_code == 409
        assert "rows" not in response.get_json()
