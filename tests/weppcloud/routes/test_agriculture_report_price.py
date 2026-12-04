"""Price persistence through project access, Flask sessions and real CSRF checks."""
import sys
from types import ModuleType, SimpleNamespace

from flask import Flask
from flask_login import LoginManager, UserMixin, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf
import pytest

from wepppy.nodb.mods.weppwq import WeppWq
from wepppy.weppcloud.routes.nodb_api import agriculture_report as routes
from wepppy.weppcloud.routes.nodb_api.omni_bp import omni_bp
from wepppy.weppcloud.utils import helpers


pytestmark = pytest.mark.routes
KEY = "nitrogen_fertilizer_price_usd_per_kg_n"
READ = "/runs/field/palouse/api/agriculture_report_price"
SAVE = "/runs/field/palouse/tasks/agriculture_report_price"


class Member(UserMixin):
    def __init__(self, name):
        self.id = name

    def has_role(self, role):
        return self.id == "root" and role == "Root"


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "fi" / "field"
    root.mkdir(parents=True)
    wd = str(root)
    WeppWq(wd, "palouse.cfg")
    ron = SimpleNamespace(wd=wd, readonly=False, mods=["omni", "weppwq"],
                          config_get_str=lambda *args: "management")
    members = {name: Member(name) for name in ("editor", "visitor", "root")}
    monkeypatch.setattr(routes.Ron, "tryGetInstance", lambda *args, **kwargs: ron)
    monkeypatch.setattr(helpers, "PRIMARY_RUNS_ROOT", str(tmp_path))
    monkeypatch.setattr(helpers, "LEGACY_RUNS_ROOT", str(tmp_path / "legacy"))
    monkeypatch.setattr(helpers, "redis_wd_cache_client", None)

    # Substitute only the ownership lookup normally backed by the application DB.
    # The route, session, CSRF, permission checks and durable NoDb all run.
    app_module = ModuleType("wepppy.weppcloud.app")
    app_module.get_run_owners = lambda runid: [members["editor"]]
    monkeypatch.setitem(sys.modules, "wepppy.weppcloud.app", app_module)
    app = Flask(__name__)
    app_module.app = app
    app.config.update(TESTING=True, SECRET_KEY="test-session")
    LoginManager(app).user_loader(members.get)
    CSRFProtect(app)
    for status in (400, 403, 404):
        app.register_error_handler(status, lambda exc: (exc.description, exc.code))
    app.register_blueprint(omni_bp)

    @app.get("/test/login/<name>")
    def login(name):
        login_user(members[name])
        return "ok"

    @app.get("/test/csrf")
    def csrf():
        return generate_csrf()

    yield app, root, ron


def _post(client, value, **kwargs):
    return client.post(SAVE, json={KEY: value}, headers={"X-CSRFToken": client.get("/test/csrf").text},
                       **kwargs)


def test_session_price_access_and_reload(project):
    app, root, ron = project
    anonymous = app.test_client()
    editor = app.test_client()
    outsider = app.test_client()
    editor.get("/test/login/editor")
    outsider.get("/test/login/visitor")

    marker = root / "nodb.version"
    marker.unlink(missing_ok=True)
    original = (root / "weppwq.nodb").read_bytes()
    assert anonymous.get(READ).status_code == 403
    (root / "PUBLIC").touch()
    assert anonymous.get(READ).json[KEY] == pytest.approx(1.19 / 0.45359237)
    assert _post(anonymous, 0).status_code == 403
    assert _post(outsider, 0).status_code == 403
    outsider.get("/test/login/root")
    assert _post(outsider, 0).status_code == 403
    assert editor.post(SAVE, json={KEY: 0}).status_code == 400
    assert _post(editor, None).status_code == 400
    assert _post(editor, 0, query_string={"pup": "other"}).status_code == 404
    assert (root / "weppwq.nodb").read_bytes() == original
    assert not marker.exists()

    assert _post(editor, 0).json == {KEY: 0}
    assert WeppWq.load_detached(str(root)).nitrogen_fertilizer_price_usd_per_kg_n == 0
    assert anonymous.get(READ).json == {KEY: 0}
    ron.readonly = True
    assert _post(editor, 3).status_code == 403
    assert editor.get(READ).json == {KEY: 0}
    ron.readonly = False
    (root / "weppwq.nodb").unlink()
    assert editor.get(READ).json == {KEY: None}
    assert _post(editor, 2).status_code == 409
    assert not (root / "weppwq.nodb").exists()

def test_project_symlink_does_not_select_another_parent(project):
    app, root, _ = project
    alias = root.parent / "field-alias"
    alias.symlink_to(root, target_is_directory=True)
    (root / "PUBLIC").touch()
    assert app.test_client().get(READ.replace("/field/", "/field-alias/")).status_code == 404


def test_report_selection_and_legacy_unitizer_loading(project, monkeypatch):
    from wepppy.nodb.unitizer import Unitizer
    from wepppy.wepp.reports import agriculture

    app, root, _ = project
    (root / "PUBLIC").touch()
    Unitizer(str(root), "palouse.cfg")
    Unitizer._instances.pop(str(root), None)
    marker = root / "nodb.version"
    marker.unlink(missing_ok=True)
    original = {p.name: p.read_bytes() for p in root.glob("*.nodb")}
    choices = [(key, key, root) for key in ("base", "agriculture_221", "agriculture_222")]
    monkeypatch.setattr(routes, "agriculture_targets", lambda wd: choices)
    monkeypatch.setattr(agriculture, "build_report", lambda targets: [key for key, _, _ in targets])
    monkeypatch.setattr(routes, "RonViewModel", lambda ron: ron)
    monkeypatch.setattr(routes, "render_template", lambda _, **ctx: ",".join(ctx["report"]))

    client = app.test_client()
    url = "/runs/field/palouse/report/agriculture_scenarios"
    assert client.get(url).text == "base,agriculture_221,agriculture_222"
    pair = client.get(url, query_string=[("omni_scenario", key) for key in ("agriculture_221", "agriculture_222")])
    assert pair.text == "agriculture_221,agriculture_222"
    assert client.get(url, query_string={"omni_scenario": "unrelated"}).status_code == 400
    assert not marker.exists()
    assert original == {p.name: p.read_bytes() for p in root.glob("*.nodb")}
