from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

pytest.importorskip("flask")
from flask import Flask
from flask_wtf import CSRFProtect
from flask_wtf.csrf import generate_csrf

import wepppy.weppcloud.routes.recorder_bp as recorder_module

pytestmark = pytest.mark.routes


class _RecorderStub:
    def __init__(self) -> None:
        self.events: list[tuple[dict, object, object]] = []

    def append_event(self, event: dict, user: object, assembler_override: object = None) -> None:
        self.events.append((event, user, assembler_override))


def _response_status(response) -> int:
    if isinstance(response, tuple):
        return int(response[1])
    return int(response.status_code)


def _response_json(response) -> dict:
    if isinstance(response, tuple):
        return response[0].get_json()
    return response.get_json()


def test_recorder_events_accepts_form_encoded_events_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = Flask(__name__)
    recorder = _RecorderStub()
    user = SimpleNamespace(email="agent@example.test")

    monkeypatch.setattr(recorder_module, "get_profile_recorder", lambda _app: recorder)
    monkeypatch.setattr(recorder_module.Ron, "getInstanceFromRunID", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(recorder_module, "current_user", user)

    payload = '[{"stage":"request","endpoint":"tasks/run"}]'
    with app.test_request_context(
        "/runs/demo-run/cfg/recorder/events",
        method="POST",
        data={"csrf_token": "csrf-test", "events": payload},
    ):
        response = recorder_module.recorder_events.__wrapped__("demo-run", "cfg")

    assert _response_status(response) == 204
    assert len(recorder.events) == 1
    stored_event, stored_user, assembler_override = recorder.events[0]
    assert stored_event["stage"] == "request"
    assert stored_event["endpoint"] == "tasks/run"
    assert stored_event["runId"] == "demo-run"
    assert stored_event["config"] == "cfg"
    assert stored_user is user
    assert assembler_override is None


def test_recorder_events_rejects_invalid_form_events_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = Flask(__name__)
    recorder = _RecorderStub()

    monkeypatch.setattr(recorder_module, "get_profile_recorder", lambda _app: recorder)
    monkeypatch.setattr(recorder_module.Ron, "getInstanceFromRunID", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(recorder_module, "current_user", SimpleNamespace(email="agent@example.test"))

    with app.test_request_context(
        "/runs/demo-run/cfg/recorder/events",
        method="POST",
        data={"csrf_token": "csrf-test", "events": "not-json"},
    ):
        response = recorder_module.recorder_events.__wrapped__("demo-run", "cfg")

    assert _response_status(response) == 400
    assert _response_json(response) == {"error": "events must be a JSON array"}
    assert recorder.events == []


@pytest.mark.parametrize("automatic", [True, False])
def test_recorder_events_requires_and_accepts_session_bound_csrf_token(
    monkeypatch: pytest.MonkeyPatch, automatic: bool,
) -> None:
    app = Flask(__name__)
    app.config.update(SECRET_KEY="recorder-csrf-test", TESTING=True, PROFILE_RECORDER_ENABLED=automatic)
    CSRFProtect(app)
    recorder = _RecorderStub()

    monkeypatch.setattr(recorder_module, "get_profile_recorder", lambda _app: recorder)
    monkeypatch.setattr(recorder_module.Ron, "getInstanceFromRunID", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(recorder_module, "current_user", SimpleNamespace(email="agent@example.test"))

    app.add_url_rule(
        "/runs/<runid>/<config>/recorder/events",
        "recorder_events_test",
        lambda runid, config: recorder_module.recorder_events.__wrapped__(runid, config),
        methods=["POST"],
    )

    @app.get("/csrf-token")
    def csrf_token() -> str:
        return generate_csrf()

    client = app.test_client()
    other_client = app.test_client()
    events = [{"stage": "request", "endpoint": "tasks/run"}]

    missing = client.post(
        "/runs/demo-run/cfg/recorder/events",
        json={"events": events},
    )
    assert missing.status_code == 400

    token = client.get("/csrf-token").get_data(as_text=True)
    wrong_session = other_client.post(
        "/runs/demo-run/cfg/recorder/events",
        json={"events": events},
        headers={"X-CSRFToken": token},
    )
    assert wrong_session.status_code == 400
    assert recorder.events == []

    accepted = client.post(
        "/runs/demo-run/cfg/recorder/events",
        json={"events": events},
        headers={"X-CSRFToken": token},
    )

    assert accepted.status_code == 204, accepted.get_data(as_text=True)
    assert len(recorder.events) == int(automatic)


@pytest.mark.parametrize('operation', ['events', 'promote'])
def test_malformed_body_before_recorder_mutation(monkeypatch, operation):
    from flask_login import LoginManager
    from wepppy.weppcloud.utils import helpers
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY='test', PROFILE_RECORDER_ENABLED=False)
    app.register_blueprint(recorder_module.recorder_bp)
    login = LoginManager(app)
    login.request_loader(lambda req: SimpleNamespace(is_authenticated=True,
        get_id=lambda: '1', has_role=lambda role: True))
    monkeypatch.setattr(helpers, 'authorize', lambda *a, **k: None)
    def unexpected(*args, **kwargs):
        pytest.fail('malformed request reached recorder mutation')
    monkeypatch.setattr(recorder_module, 'get_profile_recorder', unexpected)
    response = app.test_client().post('/runs/test/cfg/recorder/' + operation,
                                      data='{', content_type='application/json')
    assert response.status_code == 400
    assert response.json['error']['code'] == 'invalid_request'


@pytest.mark.parametrize("flag", [None, False, "", "true", 1, True])
def test_opt_in_capture_uses_the_authorized_run(tmp_path, monkeypatch, flag):
    app = Flask(__name__)
    app.config.update(PROFILE_RECORDER_ENABLED=False, PROFILE_DATA_ROOT=str(tmp_path / "data"))
    ron = SimpleNamespace(profile_recorder_assembler_enabled=flag)
    monkeypatch.setattr(recorder_module.Ron, "getInstanceFromRunID", lambda *a, **kw: ron)
    monkeypatch.setattr(recorder_module, "current_user", SimpleNamespace(is_authenticated=False))
    monkeypatch.setattr("wepppy.profile_recorder.profile_recorder.get_wd", lambda runid: tmp_path / runid)
    audit = tmp_path / "demo" / "_logs" / "profile.events.jsonl"
    audit.parent.mkdir(parents=True)
    audit.write_text("{}\n")
    event = {"id": "evt", "stage": "request", "method": "GET", "endpoint": "report/landuse/",
             "runId": "other", "run_id": "other"}
    with app.test_request_context("/runs/demo/cfg/recorder/events", method="POST", json={"events": [event]}):
        response = recorder_module.recorder_events.__wrapped__("demo", "cfg")
    assert response.status_code == 204
    assert not (tmp_path / "other").exists()
    if flag is True:
        record = json.loads(audit.read_text().splitlines()[1])
        assert record["runId"] == "demo"
        assert record.get("run_id", "demo") == "demo"
        assert (tmp_path / "data/profiles/_drafts/demo/stream/events.jsonl").is_file()
    else:
        assert audit.read_text() == "{}\n"
        assert "profile_recorder" not in app.extensions
        assert not (tmp_path / "data").exists()
