from inspect import unwrap
from pathlib import Path
from types import SimpleNamespace

from flask import Flask
import pytest

import wepppy.nodb.base as base
from tests.nodb.test_base_boundary_characterization import _RedisStub
from wepppy.nodb.core.watershed import Outlet, Watershed
import wepppy.weppcloud.routes.nodb_api.watershed_bp as routes


pytestmark = pytest.mark.unit


@pytest.mark.parametrize("view", ["query_outlet", "report_outlet"])
@pytest.mark.parametrize("available_on_read", [1, 2, 3, None])
def test_outlet_display_reads_saved_snapshot(tmp_path, monkeypatch, view, available_on_read):
    wd = str(tmp_path)
    monkeypatch.setattr(base, "redis_lock_client", _RedisStub())
    monkeypatch.setattr(base, "redis_nodb_cache_client", None)
    writer = Watershed(wd, "0.cfg")
    saved = Outlet((-118.1, 47.2), (-118.0, 47.3), 1.0, (82, 121))
    writer.outlet = saved if available_on_read == 1 else None
    waits = []

    def wait_for_writer(delay):
        waits.append(delay)
        if len(waits) + 1 == available_on_read:
            writer.outlet = saved

    monkeypatch.setattr(routes, "sleep", wait_for_writer)
    monkeypatch.setattr(routes, "load_run_context", lambda *_: SimpleNamespace(active_root=wd))
    monkeypatch.setattr(routes.Ron, "getInstance", lambda *_: SimpleNamespace(cellsize=30))
    app = Flask(__name__, template_folder=str(Path(routes.__file__).parents[2] / "templates"))
    app.jinja_env.globals["unitizer_with_units"] = lambda value, unit: f"{value} {unit}"
    app.add_url_rule("/outlet", view_func=lambda: unwrap(getattr(routes, view))("run", "config"))

    try:
        response = app.test_client().get("/outlet")
        assert response.status_code == 200
        assert waits == [0.1, 0.2][:(available_on_read or 3) - 1]
        if view == "query_outlet":
            assert response.is_json
            assert response.get_json() == (saved.as_dict() if available_on_read else None)
        elif available_on_read:
            assert "-118.0, 47.3" in response.get_data(as_text=True)
        else:
            assert response.data == b""
    finally:
        Watershed.cleanup_run_instances(wd)


def test_outlet_retry_propagates_read_failure(monkeypatch):
    monkeypatch.setattr(Watershed, "getInstance", lambda wd: SimpleNamespace(outlet=None))
    monkeypatch.setattr(routes, "sleep", lambda delay: None)

    def fail_read(wd):
        raise PermissionError(wd)

    monkeypatch.setattr(Watershed, "load_detached", fail_read)
    with pytest.raises(PermissionError):
        routes._read_outlet("/run")
