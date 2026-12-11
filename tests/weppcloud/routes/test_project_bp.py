from __future__ import annotations

from dataclasses import replace
import inspect
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict

import pytest

pytest.importorskip("flask")
from flask import Flask, abort, g
from flask_principal import Identity, RoleNeed
from flask_login import LoginManager
from werkzeug.exceptions import Forbidden

import wepppy.weppcloud.routes.nodb_api.project_bp as project_module

from tests.factories.singleton import LockedMixin, singleton_factory

RUN_ID = "test-run"
CONFIG = "cfg"

pytestmark = pytest.mark.routes


@pytest.fixture()
def project_client(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    rq_environment,
):
    """Provide a Flask client with project blueprint dependencies stubbed out."""

    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(project_module.project_bp)

    run_dir = tmp_path / RUN_ID
    run_dir.mkdir()

    helpers = __import__("wepppy.weppcloud.utils.helpers", fromlist=["authorize"])
    monkeypatch.setattr(helpers, "authorize", lambda runid, config, require_owner=False: None)
    monkeypatch.setattr(
        project_module,
        "authorize",
        lambda runid, config, require_owner=False: None,
    )

    class _CurrentUserStub:
        def __init__(self) -> None:
            self.is_authenticated = True
            self.id = "test-user-id"
            self.roles: set[str] = set()

        def has_role(self, role: str) -> bool:
            return role in self.roles

        def get_id(self) -> str:
            return self.id

    current_user_stub = _CurrentUserStub()
    monkeypatch.setattr(project_module, "current_user", current_user_stub)
    login_manager = LoginManager(app)

    @login_manager.request_loader
    def load_test_user(_request):
        return current_user_stub

    class DummyContext:
        def __init__(self, root_path: str) -> None:
            self.active_root = root_path

    def fake_load_run_context(runid: str, config: str) -> DummyContext:
        assert runid == RUN_ID
        assert config == CONFIG
        return DummyContext(str(run_dir))

    monkeypatch.setattr(project_module, "load_run_context", fake_load_run_context)

    def remove_mod(self, mod_name: str) -> None:
        if mod_name in self._mods:
            self._mods.remove(mod_name)

    RonStub = singleton_factory(
        "RonStub",
        attrs={
            "name": "",
            "scenario": "",
            "public": False,
            "readonly": False,
            "_mods": [],
        },
        methods={
            "remove_mod": remove_mod,
            "mods": property(lambda self: self._mods),
        },
        mixins=(LockedMixin,),
    )

    monkeypatch.setattr(project_module, "Ron", RonStub)
    monkeypatch.setattr(project_module, "iter_nodb_mods_subclasses", lambda: [])
    WatershedStub = singleton_factory(
        "WatershedStub",
        attrs={"delineation_backend_is_wbt": True},
        mixins=(LockedMixin,),
    )
    monkeypatch.setattr(project_module, "Watershed", WatershedStub)

    # Unit controller fixtures retain the real evaluator; PostgreSQL identity and
    # membership transactions are covered by test_feature_access.py.
    from wepppy.weppcloud.utils import feature_access_flask as feature_web
    from wepppy.weppcloud.utils.feature_access import VerifiedPrincipal, FeatureResourceContext
    current_user_stub.groups = set()
    monkeypatch.setattr(feature_web, "current_principal", lambda: VerifiedPrincipal("human", 1, frozenset(current_user_stub.roles)))
    monkeypatch.setattr(feature_web._FlaskStore, "membership", lambda self, user_id, group_key, **kwargs: (group_key in current_user_stub.groups, True))
    monkeypatch.setattr(feature_web, "resource_context", lambda wd=None, **kwargs: FeatureResourceContext(
        existing_access_allowed=True, backend="wbt", readonly=RonStub.getInstance(str(run_dir)).readonly,
        enabled_features=frozenset(RonStub.getInstance(str(run_dir)).mods),
        check_capabilities=kwargs.get("check_capabilities", True),
        internal_statement_version="internal-2026-10-01"))

    dispatched: Dict[str, Any] = {}
    dispatched["current_user"] = current_user_stub
    from wepppy.nodb.mods.roads import Roads
    class RoadsStub:
        enabled = False
        def set_enabled(self, enabled):
            self.enabled = enabled
    roads_stub = RoadsStub()
    dispatched['roads_controller'] = roads_stub
    monkeypatch.setattr(Roads, 'getInstance', lambda wd: roads_stub)

    def fake_redis_connection_kwargs(db):
        dispatched["redis_db"] = db
        return {"url": "redis://test"}

    monkeypatch.setattr(project_module, "redis_connection_kwargs", fake_redis_connection_kwargs)

    env = rq_environment
    queue_cls = env.queue_class(default_job_id="job-123")
    monkeypatch.setattr(project_module, "Queue", queue_cls)
    monkeypatch.setattr(project_module, "RedisPrep", env.redis_prep_class)

    redis_client_cls = env.redis_client_class()
    monkeypatch.setattr(project_module.redis, "Redis", redis_client_cls)

    project_rq = __import__("wepppy.rq.project_rq", fromlist=["set_run_readonly_rq"])
    monkeypatch.setattr(project_rq, "set_run_readonly_rq", lambda runid, state: None)
    monkeypatch.setattr(project_rq, "TIMEOUT", 42)

    with app.test_client() as client:
        yield client, RonStub, dispatched, str(run_dir), env

    RonStub.reset_instances()
    WatershedStub.reset_instances()


def test_setname_accepts_json_payload(project_client):
    client, RonStub, _, run_dir, _ = project_client

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/setname/",
        json={"name": " Watershed Scenario "},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {"Content": {"name": "Watershed Scenario"}}

    controller = RonStub.getInstance(run_dir)
    assert controller.name == "Watershed Scenario"


@pytest.fixture()
def ttl_client(project_client):
    client, _, _, run_dir, _ = project_client
    # Keep the real Flask-Security role decorators executable so a restrictive
    # decorator regression returns 403 instead of failing on missing app setup.
    client.application.extensions['security'] = SimpleNamespace(
        _unauthz_handler=lambda *args: abort(403),
    )

    @client.application.errorhandler(Forbidden)
    def forbidden_response(error):
        return error.get_response()

    @client.application.before_request
    def load_identity():
        identity = Identity(project_module.current_user.get_id())
        identity.provides.update(RoleNeed(role) for role in project_module.current_user.roles)
        g.identity = identity

    return client, Path(run_dir)


@pytest.mark.parametrize('roles', [set(), {'User'}, {'Dev'}, {'PowerUser'}, {'Admin'}, {'Root'}])
def test_ttl_toggle_available_to_every_authenticated_role(ttl_client, roles):
    import json

    client, run_dir = ttl_client
    project_module.current_user.roles = roles
    url = f'/runs/{RUN_ID}/{CONFIG}/tasks/set_ttl_disabled'
    for disabled in (True, False):
        response = client.post(url, json={'ttl_disabled': disabled})
        assert response.status_code == 200
        assert response.get_json()['Content']['ttl_disabled'] is disabled
        saved = json.loads((run_dir / 'TTL').read_text())
        assert saved['user_disabled'] is disabled
        assert saved['policy'] == ('disabled' if disabled else 'rolling_90d')
        assert saved['disabled_by_user_id'] == ('test-user-id' if disabled else None)


def test_ttl_toggle_rejects_anonymous_user(ttl_client):
    client, run_dir = ttl_client
    project_module.current_user.is_authenticated = False
    response = client.post(
        f'/runs/{RUN_ID}/{CONFIG}/tasks/set_ttl_disabled', json={'ttl_disabled': True},
    )
    assert response.status_code == 403
    assert not (run_dir / 'TTL').exists()


def test_ttl_toggle_preserves_run_authorization(ttl_client, monkeypatch):
    client, run_dir = ttl_client
    helpers = __import__('wepppy.weppcloud.utils.helpers', fromlist=['authorize'])

    def denied(runid, config):
        raise Forbidden()

    monkeypatch.setattr(helpers, 'authorize', denied)
    response = client.post(
        f'/runs/{RUN_ID}/{CONFIG}/tasks/set_ttl_disabled', json={'ttl_disabled': True},
    )
    assert response.status_code == 403
    assert not (run_dir / 'TTL').exists()


@pytest.mark.parametrize('payload', [{}, {'ttl_disabled': None}, {'ttl_disabled': 'invalid'}])
def test_ttl_toggle_invalid_payload_preserves_file(ttl_client, payload):
    client, run_dir = ttl_client
    url = f'/runs/{RUN_ID}/{CONFIG}/tasks/set_ttl_disabled'
    assert client.post(url, json={'ttl_disabled': True}).status_code == 200
    before = (run_dir / 'TTL').read_bytes()
    response = client.post(url, json=payload)
    assert response.get_json()['error']
    assert (run_dir / 'TTL').read_bytes() == before


def test_ttl_toggle_real_authorization_csrf_and_persistence(tmp_path, monkeypatch):
    import importlib
    import json
    from flask_login import current_user
    from flask_wtf.csrf import CSRFProtect, CSRFError, generate_csrf
    from wepppy.weppcloud.utils import helpers

    app_module = importlib.import_module('wepppy.weppcloud.app')
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY='test-only-ttl-secret')
    app.register_blueprint(project_module.project_bp)
    login = LoginManager(app)
    CSRFProtect(app)
    app.register_error_handler(CSRFError, lambda exc: ({'error': str(exc)}, 400))
    app.register_error_handler(Forbidden, lambda exc: ({'error': str(exc)}, 403))
    user = SimpleNamespace(is_authenticated=True, id=12, has_role=lambda role: False)
    login.request_loader(lambda request: user)
    monkeypatch.setattr(project_module, 'current_user', current_user)
    monkeypatch.setattr(helpers, 'get_wd', lambda *args, **kw: str(tmp_path))
    monkeypatch.setattr(project_module, 'load_run_context', lambda *args: SimpleNamespace(active_root=tmp_path))
    owners = [object()]
    monkeypatch.setattr(app_module, 'get_run_owners', lambda runid: owners)

    @app.get('/ttl-csrf')
    def token():
        return {'token': generate_csrf()}

    client = app.test_client()
    headers = {'X-CSRFToken': client.get('/ttl-csrf').json['token']}
    url = '/runs/ttl-private/cfg/tasks/set_ttl_disabled'
    path = tmp_path / 'TTL'
    assert client.post(url, json={'ttl_disabled': True}, headers=headers).status_code == 403
    assert not path.exists()
    owners[:] = [user]
    assert client.post(url, json={'ttl_disabled': True}).status_code == 400
    assert not path.exists()
    assert client.post(url, json={'ttl_disabled': True}, headers=headers).status_code == 200
    saved = json.loads(path.read_text())
    assert saved['user_disabled'] is True
    assert saved['disabled_by_user_id'] == '12'
    owners[:] = [object()]
    (tmp_path / 'PUBLIC').touch()
    assert client.post(url, json={'ttl_disabled': False}, headers=headers).status_code == 200
    assert json.loads(path.read_text())['user_disabled'] is False
    before = path.read_bytes()
    user.is_authenticated = False
    assert client.post(url, json={'ttl_disabled': True}, headers=headers).status_code == 403
    assert path.read_bytes() == before


def test_clear_locks_requires_privileged_role_and_post(project_client, monkeypatch: pytest.MonkeyPatch):
    client, _, _, _, _ = project_client
    url = f"/runs/{RUN_ID}/{CONFIG}/tasks/clear_locks"

    assert client.get(url).status_code == 405
    source = Path(project_module.__file__).read_text(encoding="utf-8")
    assert (
        "@project_bp.route('/runs/<string:runid>/<config>/tasks/clear_locks', methods=['POST'])\n"
        "@roles_accepted('Admin', 'Root', 'PowerUser')\n"
        "@authorize_and_handle_with_exception_factory"
    ) in source


def test_clear_nodb_cache_requires_privileged_role_and_post(project_client):
    client, _, _, _, _ = project_client
    url = f"/runs/{RUN_ID}/{CONFIG}/tasks/clear_nodb_cache"

    assert client.get(url).status_code == 405
    source = Path(project_module.__file__).read_text(encoding="utf-8")
    assert (
        "@project_bp.route('/runs/<string:runid>/<config>/tasks/clear_nodb_cache', methods=['POST'])\n"
        "@roles_accepted('Admin', 'Root', 'PowerUser')\n"
        "@authorize_and_handle_with_exception_factory"
    ) in source

def test_setname_defaults_to_untitled_when_blank(project_client):
    client, RonStub, _, run_dir, _ = project_client

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/setname/",
        json={"name": "   "},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {"Content": {"name": "Untitled"}}

    controller = RonStub.getInstance(run_dir)
    assert controller.name == "Untitled"


def test_setscenario_handles_form_payload(project_client):
    client, RonStub, _, run_dir, _ = project_client

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/setscenario/",
        data={"scenario": "  fire response  "},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {"Content": {"scenario": "fire response"}}

    controller = RonStub.getInstance(run_dir)
    assert controller.scenario == "fire response"


def test_set_public_accepts_boolean_variants(project_client):
    client, RonStub, _, run_dir, _ = project_client

    response_json = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_public",
        json={"public": True},
    )
    assert response_json.status_code == 200
    payload_json = response_json.get_json()
    assert payload_json == {"Content": {"public": True}}
    assert RonStub.getInstance(run_dir).public is True

    response_form = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_public",
        data={"public": "off"},
    )
    assert response_form.status_code == 200
    payload_form = response_form.get_json()
    assert payload_form == {"Content": {"public": False}}
    assert RonStub.getInstance(run_dir).public is False


def test_set_public_rejects_non_boolean_token(project_client):
    client, RonStub, _, _, _ = project_client

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_public",
        json={"public": "maybe"},
    )

    assert response.status_code == 400
    payload = response.get_json()
    assert payload["error"]["code"] == "invalid_request"


def test_set_readonly_enqueues_background_job(project_client):
    client, _, dispatched, _, env = project_client

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_readonly",
        json={"readonly": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    job_id = payload["Content"]["job_id"]
    assert payload == {"Content": {"readonly": True, "job_id": job_id}}

    assert dispatched["redis_db"] == project_module.RedisDB.RQ
    client_entry = next(
        entry
        for entry in env.recorder.redis_entries
        if isinstance(entry, tuple) and entry[1] == {"url": "redis://test"}
    )
    assert client_entry[1] == {"url": "redis://test"}
    queue_connection = env.recorder.queue_connections[0]
    assert getattr(queue_connection, "kwargs", {}) == {"url": "redis://test"}

    queue_call = env.recorder.queue_calls[0]
    project_rq = __import__("wepppy.rq.project_rq", fromlist=["set_run_readonly_rq"])
    assert queue_call.func is project_rq.set_run_readonly_rq
    assert queue_call.args == (RUN_ID, True)
    assert queue_call.timeout == 42
    assert queue_call.job.id == job_id
    assert env.redis_prep_class.getInstance(project_client[3]).job_ids["set_readonly"] == job_id


def test_delete_run_enqueues_exact_context_and_marks_ttl(
    project_client,
    monkeypatch: pytest.MonkeyPatch,
):
    client, RonStub, _, run_dir, env = project_client
    cleanup_calls: list[str] = []
    mark_calls: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        project_module.NoDbBase,
        "cleanup_run_instances",
        lambda wd: cleanup_calls.append(wd),
    )
    ttl_module = __import__(
        "wepppy.weppcloud.utils.run_ttl",
        fromlist=["mark_delete_state"],
    )
    monkeypatch.setattr(
        ttl_module,
        "mark_delete_state",
        lambda wd, state, *, touched_by: mark_calls.append(
            (wd, state, touched_by)
        ),
    )
    project_rq = __import__(
        "wepppy.rq.project_rq",
        fromlist=["delete_run_rq"],
    )
    delete_worker = lambda runid, wd: None
    monkeypatch.setattr(project_rq, "delete_run_rq", delete_worker)

    response = client.post(f"/runs/{RUN_ID}/{CONFIG}/tasks/delete/")

    assert response.status_code == 200
    queue_call = env.recorder.queue_calls[0]
    assert response.get_json() == {"Content": {"job_id": queue_call.job.id}}
    assert cleanup_calls == [run_dir]
    assert mark_calls == [(run_dir, "queued", "delete_request")]
    assert queue_call.func is delete_worker
    assert queue_call.args == (RUN_ID, run_dir)
    assert queue_call.timeout == 42
    assert RonStub.getInstance(run_dir).readonly is False


def test_delete_run_rejects_readonly_without_enqueue(project_client):
    client, RonStub, _, run_dir, env = project_client
    RonStub.getInstance(run_dir).readonly = True

    response = client.post(f"/runs/{RUN_ID}/{CONFIG}/tasks/delete/")

    assert response.status_code == 400
    assert response.get_json()["error"]["message"] == "cannot delete readonly project"
    assert env.recorder.queue_calls == []


def test_clear_nodb_cache_runtime_error_returns_error_id(
    project_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _, _, _ = project_client

    def _raise_runtime_error(_runid: str) -> list[Path]:
        raise RuntimeError("cache unavailable")

    monkeypatch.setattr(project_module, "clear_nodb_file_cache", _raise_runtime_error)

    with client.application.test_request_context(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/clear_nodb_cache",
        method="POST",
    ):
        response = inspect.unwrap(project_module.clear_nodb_cache)(RUN_ID, CONFIG)

    assert response.status_code == 503
    payload = response.get_json()
    assert payload["error"]["message"] == "cache unavailable"
    assert payload["error_id"]


def test_set_public_requires_authenticated_user(project_client):
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].is_authenticated = False

    with pytest.raises(Forbidden):
        client.post(
            f"/runs/{RUN_ID}/{CONFIG}/tasks/set_public",
            json={"public": True},
        )

    assert RonStub.getInstance(run_dir).public is False


def test_set_readonly_requires_authenticated_user(project_client):
    client, _, dispatched, _, env = project_client
    dispatched["current_user"].is_authenticated = False

    with pytest.raises(Forbidden):
        client.post(
            f"/runs/{RUN_ID}/{CONFIG}/tasks/set_readonly",
            json={"readonly": True},
        )

    assert env.recorder.queue_calls == []


def test_set_mod_enables_simple_module(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "rap_ts"
    assert payload["Content"]["enabled"] is True
    assert "rap_ts" in controller.mods


def test_set_mod_enables_features_export_module(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "features_export", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "features_export"
    assert payload["Content"]["enabled"] is True
    assert payload["Content"]["label"] == "Features Export"
    assert "features_export" in controller.mods


def test_set_mod_openet_requires_membership(project_client):
    client, RonStub, dispatched, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "openet_ts", "enabled": True},
    )

    assert response.status_code == 403
    payload = response.get_json()
    assert "feature_membership_required" in payload["error"]["message"]
    assert controller.mods == []
    assert dispatched["current_user"].roles == set()


def test_set_mod_openet_allows_acknowledged_member(project_client) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].groups = {"openet_ts"}

    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "openet_ts", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "openet_ts"
    assert payload["Content"]["enabled"] is True
    assert "openet_ts" in controller.mods


def test_set_mod_openet_denies_root_without_membership(project_client) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"Root"}

    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "openet_ts", "enabled": True},
    )

    assert response.status_code == 403
    assert controller.mods == []


def test_enabling_omni_does_not_enable_omni_contrasts(project_client) -> None:
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()["Content"]
    assert payload["mods"] == ["omni", "treatments"]
    assert "omni_contrasts" not in controller.mods


@pytest.mark.parametrize("roles", [set(), {"PowerUser"}, {"Admin"}])
def test_omni_contrasts_mutation_denied_below_dev(
    project_client,
    roles: set[str],
) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = roles
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["omni", "treatments"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni_contrasts", "enabled": True},
    )

    payload = response.get_json()
    assert "feature_membership_required" in payload["error"]["message"]
    assert controller.mods == ["omni", "treatments"]


@pytest.mark.parametrize("role", ["Dev", "Root"])
def test_omni_contrasts_mutation_allowed_for_internal_roles(
    project_client,
    role: str,
) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {role}
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["omni", "treatments"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni_contrasts", "enabled": True},
    )

    assert response.get_json()["Content"]["mods"] == [
        "omni",
        "treatments",
        "omni_contrasts",
    ]


def test_omni_contrasts_requires_omni_scenarios(project_client) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"Dev"}
    controller = RonStub.getInstance(run_dir)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni_contrasts", "enabled": True},
    )

    assert response.status_code == 403
    assert "prerequisite_required" in response.get_json()["error"]["message"]
    assert controller.mods == []


def test_disabling_omni_is_blocked_while_contrasts_active(project_client) -> None:
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["omni", "treatments", "omni_contrasts"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni", "enabled": False},
    )

    assert "Disable Omni Contrasts" in response.get_json()["error"]["message"]
    assert "omni" in controller.mods


@pytest.mark.parametrize("has_omni_state", [False, True])
def test_dev_can_remove_legacy_contrasts_without_omni_prerequisite(
    project_client,
    has_omni_state: bool,
) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"Dev"}
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["omni_contrasts"]
    omni_state_path = Path(run_dir) / "omni.nodb"
    if has_omni_state:
        omni_state_path.write_text("legacy omni state", encoding="utf-8")

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "omni_contrasts", "enabled": False},
    )

    assert response.get_json()["Content"]["mods"] == []
    assert omni_state_path.exists() is has_omni_state


def test_set_mod_debris_flow_requires_poweruser_or_higher(project_client) -> None:
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "debris_flow", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "restricted to PowerUser users" in payload["error"]["message"]
    assert controller.mods == []


def test_set_mod_rusle_requires_disturbed(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rusle", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires Disturbed" in payload["error"]["message"]
    assert "rusle" not in controller.mods


def test_set_mod_rusle_requires_wbt_backend(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["disturbed"]
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = False

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rusle", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires the WBT delineation backend" in payload["error"]["message"]
    assert "rusle" not in controller.mods


def test_set_mod_rusle_allows_when_disturbed_enabled(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["disturbed"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rusle", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "rusle"
    assert payload["Content"]["enabled"] is True
    assert "rusle" in controller.mods
    assert "disturbed" in controller.mods
    assert "polaris" in controller.mods


def test_set_mod_roads_requires_wbt_backend(project_client):
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"PowerUser"}
    dispatched["current_user"].groups.add("roads")
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = False

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "roads", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires the WBT delineation backend" in payload["error"]["message"]
    assert "roads" not in controller.mods


def test_set_mod_roads_allows_when_wbt_backend(project_client):
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"PowerUser"}
    dispatched["current_user"].groups.add("roads")
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = True

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "roads", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "roads"
    assert payload["Content"]["enabled"] is True
    assert "roads" in controller.mods
    assert dispatched["roads_controller"].enabled is True


def test_set_mod_geneva_requires_wbt_backend(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = False

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "geneva", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires the WBT delineation backend" in payload["error"]["message"]
    assert "geneva" not in controller.mods


def test_set_mod_geneva_allows_when_wbt_backend(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = True

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "geneva", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "geneva"
    assert payload["Content"]["enabled"] is True
    assert "geneva" in controller.mods


def test_set_mod_enforces_registry_backend_requirements_generically(project_client, monkeypatch):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    project_module.Watershed.getInstance(run_dir).delineation_backend_is_wbt = False

    registry_map = dict(project_module.feature_registry_by_id())
    registry_map["rap_ts"] = replace(registry_map["rap_ts"], requires_backend="wbt")
    monkeypatch.setattr(project_module, "feature_registry_by_id", lambda: registry_map)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires the WBT delineation backend" in payload["error"]["message"]
    assert "rap_ts" not in controller.mods


def test_set_mod_enforces_registry_required_features_generically(project_client, monkeypatch):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []

    registry_map = dict(project_module.feature_registry_by_id())
    registry_map["rap_ts"] = replace(registry_map["rap_ts"], requires_features=("openet_ts",))
    monkeypatch.setattr(project_module, "feature_registry_by_id", lambda: registry_map)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "requires OpenET Time Series to be enabled" in payload["error"]["message"]
    assert "rap_ts" not in controller.mods


def test_set_mod_disables_module_when_no_guards(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["rap_ts"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": False},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["enabled"] is False
    assert controller.mods == []


def test_set_mod_blocks_dependency_violation(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["omni", "treatments"]

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "treatments", "enabled": False},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "Disable Omni" in payload["error"]["message"]
    assert controller.mods == ["omni", "treatments"]


def test_set_mod_rejects_unknown_module(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "unknown", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert "Unknown module" in payload["error"]["message"]
    assert controller.mods == []


def test_set_mod_disable_moves_nodb_to_backup(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = ["rap_ts"]
    nodb_path = Path(run_dir) / "rap_ts.nodb"
    nodb_path.write_text("state-data")

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": False},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "rap_ts"
    assert payload["Content"]["enabled"] is False
    backup_path = Path(run_dir) / "rap_ts.bak"
    assert not nodb_path.exists()
    assert backup_path.exists()
    assert backup_path.read_text() == "state-data"


def test_set_mod_enable_restores_backup(project_client):
    client, RonStub, _, run_dir, _ = project_client
    controller = RonStub.getInstance(run_dir)
    controller._mods = []
    backup_path = Path(run_dir) / "rap_ts.bak"
    backup_path.write_text("restored-state")

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "rap_ts"
    assert payload["Content"]["enabled"] is True
    nodb_path = Path(run_dir) / "rap_ts.nodb"
    assert nodb_path.exists()
    assert nodb_path.read_text() == "restored-state"
    assert not backup_path.exists()


def test_set_mod_imports_missing_mod_class(project_client, monkeypatch: pytest.MonkeyPatch) -> None:
    client, RonStub, dispatched, run_dir, _ = project_client
    dispatched["current_user"].roles = {"PowerUser"}
    controller = RonStub.getInstance(run_dir)
    assert controller.mods == []

    created = {"called": False}

    class DebrisFlowStub(project_module.NoDbBase):
        filename = "debris_flow.nodb"

        def __init__(self, wd: str, cfg_fn: str, run_group=None, group_name=None) -> None:
            created["called"] = True
            Path(wd).joinpath(self.filename).write_text("stub")

    calls = {"iter": 0, "imported": 0}

    def fake_iter():
        calls["iter"] += 1
        if calls["iter"] == 1:
            return iter([])
        return iter([("debris_flow", DebrisFlowStub)])

    def fake_import(mod_name: str) -> None:
        calls["imported"] += 1

    monkeypatch.setattr(project_module, "iter_nodb_mods_subclasses", fake_iter)
    monkeypatch.setattr(project_module.NoDbBase, "_import_mod_module", fake_import)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "debris_flow", "enabled": True},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "debris_flow"
    assert payload["Content"]["enabled"] is True
    assert "debris_flow" in controller.mods
    assert calls["imported"] == 1
    assert created["called"] is True
    assert Path(run_dir).joinpath("debris_flow.nodb").exists()


def test_set_mod_returns_stacktrace_details_on_unexpected_error(
    project_client,
    monkeypatch: pytest.MonkeyPatch,
):
    client, _, _, _, _ = project_client

    def _boom(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(project_module, "set_project_mod_state", _boom)

    response = client.post(
        f"/runs/{RUN_ID}/{CONFIG}/tasks/set_mod",
        json={"mod": "rap_ts", "enabled": True},
    )

    assert response.status_code == 500
    payload = response.get_json()
    assert payload["error"]["message"] == "Error updating module state"
    assert payload["error_id"]
    details = payload["error"]["details"]
    assert "Traceback (most recent call last):" in details
    assert "RuntimeError: boom" in details


def test_set_mod_roads_conflict_is_explicit(project_client):
    from tests.roads_lifecycle_fixtures import write_current_roads_fixture
    from wepppy.wepp.interchange import _roads_lifecycle as lifecycle
    client, _, dispatched, run_dir, _ = project_client
    dispatched['current_user'].roles = {'PowerUser'}
    dispatched["current_user"].groups.add("roads")
    write_current_roads_fixture(run_dir)
    with lifecycle.current_read(run_dir):
        response = client.post(f'/runs/{RUN_ID}/{CONFIG}/tasks/set_mod',
                               json={'mod': 'roads', 'enabled': True})
    assert response.status_code == 409
    assert response.get_json()['error']['code'] == 'roads_operation_busy'
    assert response.headers['Cache-Control'] == 'no-store'


@pytest.mark.parametrize('roles,expected', [([], 403), (['PowerUser'], 403), (['Admin'], 403), (['Root'], 403), (['Dev'], 200)])
def test_developer_mode_role_boundary(project_client, monkeypatch, roles, expected):
    client, RonStub, _, run_dir, _ = project_client
    project_module.current_user.roles = set(roles)
    ron = RonStub.getInstance(run_dir)
    calls = []
    ron.enable_developer_mode = lambda: calls.append('enabled')
    response = client.post(f'/runs/{RUN_ID}/{CONFIG}/tasks/enable_developer_mode', json={})
    assert response.status_code == expected
    assert calls == (['enabled'] if expected == 200 else [])
    if expected == 200:
        assert response.json == {'Content': {'developer_mode': True}}


@pytest.mark.parametrize('payload', [None, [], True, {'developer_mode': True}, {'developer_mode': False}])
def test_developer_mode_rejects_payload_overrides(project_client, payload):
    client, RonStub, _, run_dir, _ = project_client
    project_module.current_user.roles = {'Dev'}
    ron = RonStub.getInstance(run_dir)
    ron.enable_developer_mode = lambda: pytest.fail('invalid request mutated mode')
    response = client.post(f'/runs/{RUN_ID}/{CONFIG}/tasks/enable_developer_mode', json=payload)
    assert response.status_code == 400


def test_developer_mode_readonly_and_csrf(project_client):
    from flask_wtf.csrf import CSRFProtect, CSRFError, generate_csrf
    client, RonStub, _, run_dir, _ = project_client
    project_module.current_user.roles = {'Dev'}
    app = client.application
    app.secret_key = 'test-only-csrf-key'
    CSRFProtect(app)
    app.register_error_handler(CSRFError, lambda error: ({"error": str(error)}, 400))
    @app.get('/csrf-test')
    def csrf_test():
        return {'token': generate_csrf()}
    ron = RonStub.getInstance(run_dir)
    calls = []
    ron.enable_developer_mode = lambda: calls.append('enabled')
    url = f'/runs/{RUN_ID}/{CONFIG}/tasks/enable_developer_mode'
    assert client.post(url, json={}).status_code == 400
    assert calls == []
    token = client.get('/csrf-test').json['token']
    ron.readonly = True
    assert client.post(url, json={}, headers={'X-CSRFToken': token}).status_code == 403
    assert calls == []
    ron.readonly = False
    assert client.post(url, json={}, headers={'X-CSRFToken': token}).status_code == 200
    assert calls == ['enabled']


def test_developer_activation_real_authorization_and_persistence(tmp_path, monkeypatch):
    """Real auth predicate, CSRF and locked Ron; only identity/path lookup is scoped."""
    from flask_wtf.csrf import CSRFProtect, CSRFError, generate_csrf
    from flask_login import current_user
    from types import SimpleNamespace
    import importlib
    from wepppy.nodb.core.ron import Ron
    from wepppy.weppcloud.utils import helpers
    app_module = importlib.import_module('wepppy.weppcloud.app')
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY='test-only-dm-secret')
    app.register_blueprint(project_module.project_bp)
    login = LoginManager(app)
    CSRFProtect(app)
    app.register_error_handler(CSRFError, lambda exc: ({'error': str(exc)}, 400))
    app.register_error_handler(Forbidden, lambda exc: ({'error': str(exc)}, 403))
    user = SimpleNamespace(is_authenticated=True, id=12, has_role=lambda role: role == 'Dev')
    login.request_loader(lambda request: user)
    monkeypatch.setattr(project_module, 'current_user', current_user)
    monkeypatch.setattr(helpers, 'get_wd', lambda *args, **kw: str(tmp_path))
    monkeypatch.setattr(project_module, 'load_run_context', lambda *args: SimpleNamespace(active_root=tmp_path))
    owners = [object()]
    monkeypatch.setattr(app_module, 'get_run_owners', lambda runid: owners)
    @app.get('/dm-csrf')
    def token():
        return {'token': generate_csrf()}
    ron = Ron(str(tmp_path), 'canada-wbt-mofe.cfg', initialize_components=False)
    (tmp_path / 'PUBLIC').unlink(missing_ok=True)
    before = (tmp_path / 'ron.nodb').read_bytes()
    client = app.test_client()
    headers = {'X-CSRFToken': client.get('/dm-csrf').json['token']}
    url = '/runs/dm-private/cfg/tasks/enable_developer_mode'
    assert client.post(url, json={}, headers=headers).status_code == 403
    assert (tmp_path / 'ron.nodb').read_bytes() == before
    owners[:] = [user]
    (tmp_path / 'READONLY').touch()
    assert client.post(url, json={}, headers=headers).status_code == 403
    (tmp_path / 'READONLY').unlink()
    assert client.post(url, json={}).status_code == 400
    assert Ron.load_detached(str(tmp_path)).developer_mode is False
    assert client.post(url, json={}, headers=headers).status_code == 200
    assert Ron.load_detached(str(tmp_path)).developer_mode is True


@pytest.mark.parametrize('body', ['{', 'null', '[]'])
def test_malformed_name_preserves_real_persistence_and_cache(monkeypatch, tmp_path, body):
    from wepppy.nodb.core import Ron
    from types import SimpleNamespace
    from wepppy.weppcloud.utils import helpers
    wd = str(tmp_path)
    app = Flask(__name__)
    app.register_blueprint(project_module.project_bp)
    monkeypatch.setattr(helpers, 'authorize', lambda *a, **k: None)
    monkeypatch.setattr(helpers, 'get_wd', lambda *a, **k: wd)
    monkeypatch.setattr(project_module, 'load_run_context', lambda *a: SimpleNamespace(active_root=tmp_path))
    client = app.test_client()
    real = Ron(wd, 'canada-wbt-mofe.cfg', initialize_components=False)
    real.name = 'accepted name'
    monkeypatch.setattr(project_module, 'Ron', Ron)
    path = Path(wd)/'ron.nodb'
    before = path.read_bytes()
    response = client.post(f'/runs/{RUN_ID}/{CONFIG}/tasks/setname/',data=body,content_type='application/json')
    assert response.status_code == 400
    assert response.json['error']['code'] == 'invalid_request'
    assert path.read_bytes() == before
    assert Ron.load_detached(wd).name == 'accepted name'
    assert Ron.getInstance(wd).name == 'accepted name'
    valid = client.post(f'/runs/{RUN_ID}/{CONFIG}/tasks/setname/',json={'name':'next name'})
    assert valid.status_code == 200, valid.data
    assert Ron.load_detached(wd).name == 'next name'


def test_malformed_payload_route_matrix(project_client, tmp_path, monkeypatch):
    from tests.factories.request_payload import assert_malformed_routes
    from flask import g
    from flask_principal import Identity, RoleNeed
    client = project_client[0]
    monkeypatch.setattr(project_module, 'get_run_owners_lazy', lambda runid: [])
    monkeypatch.setattr(project_module, 'get_user_models', lambda: (None, None, None))
    project_module.current_user.roles = {'Admin', 'Root', 'PowerUser'}
    @client.application.before_request
    def principal():
        g.identity = Identity('test-user-id')
        g.identity.provides.update({RoleNeed('Admin'), RoleNeed('Root'), RoleNeed('PowerUser')})
    assert_malformed_routes(project_client[0], RUN_ID, CONFIG, tmp_path)


def test_water_quality_inputs_follow_beta_mod_and_persist(project_client, monkeypatch):
    from wepppy.nodb.mods.weppwq import WeppWq

    client, RonStub, dispatched, wd, _ = project_client
    model = WeppWq(wd, "canada-wbt-mofe.cfg")
    url = f"/runs/{RUN_ID}/{CONFIG}/tasks/weppwq"
    payload = {"action": "save", "hillslope": 7, "text": "schema_version = 1"}
    assert client.post(url, json=payload).status_code == 403
    def allow_wq(feature, *, wd):
        assert feature == "weppwq"

    monkeypatch.setattr(project_module, "require_feature", allow_wq)
    assert client.post(url, json=payload).status_code == 403
    RonStub.getInstance(wd)._mods = ["weppwq"]
    assert client.post(url, json={**payload, "text": "old positional manifest"}).status_code == 400
    assert client.post(url, json=payload).status_code == 200
    saved = WeppWq.load_detached(wd)
    assert saved.controls == {"7": "schema_version = 1\n"}
    base = Path(wd) / "p7.wq"
    base.write_text("base")
    scenario = Path(wd) / "scenario"
    scenario.mkdir()
    (scenario / "p7.wq").symlink_to(base)
    inherited_outputs = []
    for product in ("dailyChemicals.txt", "chemgraph.txt"):
        source = Path(wd) / f"p7.wq.{product}"
        source.write_text("base result")
        link = scenario / source.name
        link.symlink_to(source)
        inherited_outputs.append((source, link))
    assert Path(saved.materialize(7, scenario)).read_text() == "schema_version = 1\n"
    assert base.read_text() == "base"
    for source, link in inherited_outputs:
        assert not link.is_symlink()
        link.write_text("scenario result")
        assert source.read_text() == "base result"
    assert saved.materialize(8, scenario) is None
    assert client.post(url, json={"action": "remove", "hillslope": 7}).status_code == 200
    assert model.load_detached(wd).controls == {}
