from __future__ import annotations

from importlib import import_module
from inspect import unwrap
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest
from flask import Flask
from werkzeug.exceptions import Forbidden, NotFound

deval_module = import_module("wepppy.weppcloud.routes.weppcloudr")
cap_guard = import_module("wepppy.weppcloud.utils.cap_guard")
run_context_module = import_module("wepppy.weppcloud.routes._run_context")

pytestmark = pytest.mark.routes


class _RedisContext:
    def __init__(self, **_kwargs: object) -> None:
        pass

    def __enter__(self) -> object:
        return object()

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        return False


@pytest.mark.parametrize(
    ("skip_cache", "file_exists", "job_status", "expected"),
    [
        (False, True, "finished", ("job-1", "finished")),
        (False, False, "started", ("job-1", "started")),
        (True, True, "queued", ("job-1", "queued")),
    ],
)
def test_determine_job_retains_cached_or_active_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    skip_cache: bool,
    file_exists: bool,
    job_status: str,
    expected: tuple[str, str],
) -> None:
    ctx = SimpleNamespace(
        active_root=tmp_path,
        run_root=tmp_path,
        config="cfg",
        pup_relpath=None,
    )
    prep = SimpleNamespace(get_rq_job_id=lambda _key: "job-1")
    output = tmp_path / "export" / "WEPPcloudR" / "deval_run-1.htm"
    if file_exists:
        output.parent.mkdir(parents=True)
        output.write_text("cached", encoding="utf-8")

    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _ctx: prep)
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_args: {})
    monkeypatch.setattr(
        deval_module,
        "_lookup_job_status",
        lambda _conn, _job_id, _runid, _config, _active_root: job_status,
    )
    monkeypatch.setattr(
        deval_module,
        "_enqueue_deval_job",
        lambda *_args, **_kwargs: pytest.fail("unexpected enqueue"),
    )

    assert deval_module._determine_job(
        ctx,
        "run-1",
        "cfg",
        skip_cache=skip_cache,
    ) == expected


def test_determine_job_enqueues_when_cache_and_active_job_are_absent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ctx = SimpleNamespace(
        active_root=tmp_path,
        run_root=tmp_path,
        config="cfg",
        pup_relpath=None,
    )
    prep = SimpleNamespace(
        get_rq_job_id=lambda _key: None,
        set_rq_job_id=lambda key, value: captured.update(prep_key=key, prep_job_id=value),
    )
    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _ctx: prep)
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_args: {})
    monkeypatch.setattr(
        deval_module,
        "_enqueue_deval_job",
        lambda _ctx, runid, config, *, skip_cache: (
            f"{runid}:{config}:{skip_cache}",
            "queued",
        ),
    )

    assert deval_module._determine_job(
        ctx,
        "run-1",
        "cfg",
        skip_cache=False,
    ) == ("run-1:cfg:True", "queued")


def test_deval_tracking_uses_parent_prep_and_lossless_pup_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    requested: list[str] = []
    monkeypatch.setattr(
        deval_module.RedisPrep,
        "tryGetInstance",
        lambda path: requested.append(path) or SimpleNamespace(run_id=Path(path).name),
    )
    contexts = [
        SimpleNamespace(
            run_root=tmp_path / parent,
            active_root=tmp_path / parent / "_pups" / "omni" / "scenarios" / "shared",
            config="cfg/a",
            pup_relpath="omni/scenarios/shared",
        )
        for parent in ("parent-a", "parent-b")
    ]

    preps = [deval_module._resolve_prep(ctx) for ctx in contexts]

    assert requested == [str(ctx.run_root) for ctx in contexts]
    assert [prep.run_id for prep in preps] == ["parent-a", "parent-b"]
    assert deval_module._deval_job_key(contexts[0]) == (
        "deval_details:cfg%2Fa:omni%2Fscenarios%2Fshared"
    )


def test_determine_job_replaces_foreign_tracked_job(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ctx = SimpleNamespace(
        active_root=tmp_path / "_pups" / "shared",
        run_root=tmp_path,
        config="cfg",
        pup_relpath="shared",
    )
    prep = SimpleNamespace(get_rq_job_id=lambda _key: "foreign-job")
    cleared: list[tuple[object, str]] = []
    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _ctx: prep)
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_args: {})
    monkeypatch.setattr(
        deval_module,
        "_lookup_job_status",
        lambda *_args: "foreign",
    )
    monkeypatch.setattr(
        deval_module,
        "_clear_tracked_job",
        lambda owner, key: cleared.append((owner, key)),
    )
    monkeypatch.setattr(
        deval_module,
        "_enqueue_deval_job",
        lambda *_args, **_kwargs: ("replacement-job", "queued"),
    )

    assert deval_module._determine_job(
        ctx,
        "run-1",
        "cfg",
        skip_cache=False,
    ) == ("replacement-job", "queued")
    assert cleared == []


@pytest.mark.parametrize(
    ("func_name", "args", "expected"),
    [
        (
            "wepppy.rq.weppcloudr_rq.render_deval_details_rq",
            ("run-1", "cfg", "/runs/run-1"),
            "started",
        ),
        (
            "wepppy.rq.weppcloudr_rq.render_deval_details_rq",
            ("other-run", "cfg", "/runs/other-run"),
            "foreign",
        ),
        (
            "wepppy.rq.weppcloudr_rq.render_deval_details_rq",
            ("run-1", "other-cfg", "/runs/run-1"),
            "foreign",
        ),
        (
            "wepppy.rq.weppcloudr_rq.render_deval_details_rq",
            ("run-1", "cfg", "/runs/other-run"),
            "foreign",
        ),
        (
            "wepppy.rq.other.run",
            ("run-1", "cfg", "/runs/run-1"),
            "foreign",
        ),
    ],
)
def test_lookup_job_status_validates_job_ownership(
    monkeypatch: pytest.MonkeyPatch,
    func_name: str,
    args: tuple[str, str, str],
    expected: str,
) -> None:
    from rq.job import JobStatus

    job = SimpleNamespace(
        func_name=func_name,
        args=args,
        get_status=lambda: JobStatus.STARTED,
    )
    monkeypatch.setattr(
        deval_module.Job,
        "fetch",
        lambda _job_id, connection: job,
    )

    status = deval_module._lookup_job_status(
        object(),
        "job-1",
        "run-1",
        "cfg",
        Path("/runs/run-1"),
    )
    assert status == expected
    assert type(status) is str


def test_pup_validation_error_does_not_disclose_paths(tmp_path: Path) -> None:
    run_root = tmp_path / "private-run"
    run_root.mkdir()
    app = Flask(__name__)

    with app.test_request_context("/"):
        with pytest.raises(NotFound) as exc_info:
            run_context_module._validate_pup_root(run_root, "../../secret")

    assert exc_info.value.description == "Unknown pup project"
    assert str(run_root) not in exc_info.value.description
    assert "secret" not in exc_info.value.description


def test_enqueue_deval_job_passes_exact_active_root_and_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    ctx = SimpleNamespace(
        active_root=tmp_path / "active",
        run_root=tmp_path,
        config="cfg",
        pup_relpath="pup-a",
    )

    class _Queue:
        def __init__(self, *, connection: object) -> None:
            captured["connection"] = connection
            self.name = "default"

        def enqueue_call(self, **kwargs: object) -> SimpleNamespace:
            captured.update(kwargs)
            return SimpleNamespace(id="job-new")

    prep = SimpleNamespace(
        get_rq_job_id=lambda _key: None,
        set_rq_job_id=lambda key, value: captured.update(prep_key=key, prep_job_id=value),
    )
    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _ctx: prep)
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_args: {})
    monkeypatch.setattr(deval_module, "Queue", _Queue)
    monkeypatch.setattr(
        deval_module,
        "rq_submission_lock",
        lambda *args, **kwargs: nullcontext(SimpleNamespace(checkpoint=lambda: None)),
    )

    app = Flask(__name__)
    app.config.update(
        WEPPCLOUDR_CONTAINER="renderer",
        WEPPCLOUDR_COMMAND_TIMEOUT=120,
        WEPPCLOUDR_JOB_TIMEOUT=180,
    )
    with app.app_context():
        result = deval_module._enqueue_deval_job(
            ctx,
            "run-1",
            "cfg",
            skip_cache=True,
        )

    assert result == ("job-new", "queued")
    assert captured["func"] is deval_module.render_deval_details_rq
    assert captured["args"] == ("run-1", "cfg", str(ctx.active_root))
    assert captured["kwargs"] == {
        "skip_cache": True,
        "run_root": str(ctx.run_root),
        "backend": "docker-exec",
        "container_name": "renderer",
        "timeout": 120,
    }
    assert captured["timeout"] == 180
    assert captured["retry"] is None


def test_enqueue_deval_job_uses_dedicated_kubernetes_queue_and_contract_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    ctx = SimpleNamespace(
        active_root=tmp_path / "_pups" / "shared",
        run_root=tmp_path,
        config="cfg",
        pup_relpath="shared",
    )

    class _Queue:
        def __init__(self, *, name: str, connection: object) -> None:
            captured["queue_name"] = name
            captured["connection"] = connection
            self.name = name

        def enqueue_call(self, **kwargs: object) -> SimpleNamespace:
            captured.update(kwargs)
            return SimpleNamespace(id="job-k8s")

    prep = SimpleNamespace(
        get_rq_job_id=lambda _key: None,
        set_rq_job_id=lambda key, value: captured.update(prep_key=key, prep_job_id=value),
    )
    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _ctx: prep)
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_args: {})
    monkeypatch.setattr(deval_module, "Queue", _Queue)
    monkeypatch.setattr(
        deval_module,
        "rq_submission_lock",
        lambda *args, **kwargs: nullcontext(SimpleNamespace(checkpoint=lambda: None)),
    )
    monkeypatch.setattr(deval_module, "new_rq_job_id", lambda: "render-job-id")

    app = Flask(__name__)
    app.config.update(
        WEPPCLOUDR_EXECUTION_BACKEND="kubernetes-job",
        WEPPCLOUDR_K8S_QUEUE="weppcloudr-render",
        WEPPCLOUDR_K8S_CONTROL_PLANE_URL="https://render-controller",
        WEPPCLOUDR_K8S_IDENTITY_TOKEN_FILE="/var/run/secrets/render-token",
        WEPPCLOUDR_K8S_NAMESPACE="weppcloudr-render",
        WEPPCLOUDR_K8S_IMAGE="sha256:" + "a" * 64,
        WEPPCLOUDR_DEPLOYMENT_REVISION="abc123",
        WEPPCLOUDR_JOB_TIMEOUT=1800,
    )
    with app.app_context():
        result = deval_module._enqueue_deval_job(
            ctx,
            "run-1",
            "cfg",
            skip_cache=False,
        )

    assert result == ("job-k8s", "queued")
    assert captured["queue_name"] == "weppcloudr-render"
    assert captured["kwargs"] == {
        "skip_cache": False,
        "run_root": str(ctx.run_root),
        "backend": "kubernetes-job",
        "timeout": 720,
        "control_plane_url": "https://render-controller",
        "control_plane_token_file": "/var/run/secrets/render-token",
        "control_plane_namespace": "weppcloudr-render",
        "renderer_image_digest": "sha256:" + "a" * 64,
        "deployment_revision": "abc123",
    }
    assert captured["retry"].max == 3
    assert captured["retry"].intervals == [10, 30, 60]
    assert captured["job_id"] == "render-job-id"
    assert captured["meta"] == {
        "render_backend": "kubernetes-job",
        "render_request_digest": captured["meta"]["render_request_digest"],
        "render_cleanup_state": "not-created",
        "cancel_requested": False,
    }
    assert len(captured["meta"]["render_request_digest"]) == 64


def test_deval_route_authorizes_before_interchange_or_enqueue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ctx = SimpleNamespace(
        active_root=tmp_path,
        run_root=tmp_path,
        config="cfg",
        pup_relpath=None,
    )
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_args: ctx)
    monkeypatch.setattr(
        deval_module,
        "authorize",
        lambda *_args: (_ for _ in ()).throw(Forbidden()),
    )
    monkeypatch.setattr(
        deval_module,
        "_ensure_interchange",
        lambda _ctx: pytest.fail("interchange must not run"),
    )
    monkeypatch.setattr(
        deval_module,
        "_determine_job",
        lambda *_args, **_kwargs: pytest.fail("enqueue must not run"),
    )

    app = Flask(__name__)
    with app.test_request_context("/runs/run-1/cfg/report/deval_details"):
        with pytest.raises(Forbidden):
            unwrap(deval_module.deval_details)("run-1", "cfg")


def test_deval_route_requires_cap_before_authorization_for_anonymous_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(
        cap_guard,
        "current_user",
        SimpleNamespace(is_authenticated=False),
    )
    monkeypatch.setattr(cap_guard, "_cap_session_valid", lambda _ttl: False)
    monkeypatch.setattr(
        cap_guard,
        "cap_gate_response",
        lambda **kwargs: captured.update(kwargs) or "cap-gate",
    )
    monkeypatch.setattr(
        deval_module,
        "authorize",
        lambda *_args: pytest.fail("authorization must wait for CAP"),
    )

    app = Flask(__name__)
    app.secret_key = "test"
    with app.test_request_context("/runs/run-1/cfg/report/deval_details"):
        response = deval_module.deval_details("run-1", "cfg")

    assert response == "cap-gate"
    assert captured["reason"] == "Complete verification to view report details."


def test_deval_route_authenticated_cap_bypass_still_authorizes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        cap_guard,
        "current_user",
        SimpleNamespace(is_authenticated=True),
    )
    monkeypatch.setattr(
        deval_module,
        "authorize",
        lambda *_args: (_ for _ in ()).throw(Forbidden()),
    )

    app = Flask(__name__)
    with app.test_request_context("/runs/run-1/cfg/report/deval_details"):
        with pytest.raises(Forbidden):
            deval_module.deval_details("run-1", "cfg")


def test_deval_registered_route_caps_before_filesystem_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        cap_guard,
        "current_user",
        SimpleNamespace(is_authenticated=False),
    )
    monkeypatch.setattr(cap_guard, "_cap_session_valid", lambda _ttl: False)
    monkeypatch.setattr(cap_guard, "cap_gate_response", lambda **_kwargs: "cap-gate")
    monkeypatch.setattr(
        deval_module,
        "load_run_context",
        lambda *_args: pytest.fail("filesystem context must wait for CAP"),
    )

    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(deval_module.weppcloudr_bp)

    response = app.test_client().get("/runs/missing/cfg/report/deval_details")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == "cap-gate"


def test_deval_route_rejects_symlinked_report_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    active_root = tmp_path / "run"
    outside = tmp_path / "outside"
    (active_root / "export").mkdir(parents=True)
    outside.mkdir()
    (active_root / "export" / "WEPPcloudR").symlink_to(outside, target_is_directory=True)
    ctx = SimpleNamespace(
        active_root=active_root,
        run_root=active_root,
        config="cfg",
        pup_relpath=None,
    )
    monkeypatch.setattr(deval_module, "authorize", lambda *_args: None)
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_args: ctx)
    monkeypatch.setattr(deval_module, "_ensure_interchange", lambda *_args: None)

    app = Flask(__name__)
    with app.test_request_context("/runs/run-1/cfg/report/deval_details"):
        with pytest.raises(NotFound, match="DEVAL report path is invalid"):
            unwrap(deval_module.deval_details)("run-1", "cfg")


def test_deval_route_serves_cached_report_without_enqueue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ctx = SimpleNamespace(
        active_root=tmp_path,
        run_root=tmp_path,
        config="cfg",
        pup_relpath=None,
    )
    output = tmp_path / "export" / "WEPPcloudR" / "deval_run-1.htm"
    output.parent.mkdir(parents=True)
    output.write_text("<h1>cached report</h1>", encoding="utf-8")
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_args: ctx)
    monkeypatch.setattr(deval_module, "authorize", lambda *_args: None)
    monkeypatch.setattr(deval_module, "_ensure_interchange", lambda *_args: None)
    monkeypatch.setattr(
        deval_module,
        "_determine_job",
        lambda *_args, **_kwargs: ("job-old", "finished"),
    )

    app = Flask(__name__)
    with app.test_request_context("/runs/run-1/cfg/report/deval_details"):
        response = unwrap(deval_module.deval_details)("run-1", "cfg")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == "<h1>cached report</h1>"
    assert response.headers["X-Report-Cache"] == "hit"
    assert response.headers["Cache-Control"] == "no-store, max-age=0, must-revalidate"


def test_deval_route_renders_loading_context_and_preserves_pup_refresh(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    ctx = SimpleNamespace(
        active_root=tmp_path / "_pups" / "pup-a",
        run_root=tmp_path,
        config="cfg",
        pup_relpath="pup-a",
    )
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_args: ctx)
    monkeypatch.setattr(deval_module, "authorize", lambda *_args: None)
    monkeypatch.setattr(deval_module, "_ensure_interchange", lambda *_args: None)
    monkeypatch.setattr(
        deval_module,
        "_determine_job",
        lambda *_args, **_kwargs: ("job-1", "queued"),
    )
    monkeypatch.setattr(
        deval_module,
        "url_for_run",
        lambda endpoint, **kwargs: f"/{endpoint}?pup={kwargs.get('pup', '')}",
    )
    monkeypatch.setattr(
        deval_module,
        "url_for",
        lambda endpoint, **kwargs: f"/{endpoint}/{kwargs['job_id']}",
    )
    monkeypatch.setattr(
        deval_module,
        "render_template",
        lambda template, **context: captured.update(context) or template,
    )

    app = Flask(__name__)
    with app.test_request_context(
        "/runs/run-1/cfg/report/deval_details?no-cache=1&pup=pup-a"
    ):
        response = unwrap(deval_module.deval_details)("run-1", "cfg")

    assert response.status_code == 202
    assert response.headers["Cache-Control"] == "no-store, max-age=0, must-revalidate"
    assert captured == {
        "runid": "run-1",
        "config": "cfg",
        "job_id": "job-1",
        "job_status": "queued",
        "job_dashboard_url": "/rq_job_dashboard.job_dashboard_route/job-1",
        "refresh_url": "/weppcloud.deval_details?pup=pup-a",
        "skip_cache": True,
    }


def test_deval_loading_chip_renders_rq_status_value(monkeypatch):
    from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader
    from rq.job import JobStatus

    root = Path("/runs/run-1")
    render = deval_module.render_deval_details_rq
    monkeypatch.setattr(deval_module.Job, "fetch", lambda *args, **kwargs: SimpleNamespace(
        func_name=f"{render.__module__}.{render.__name__}", origin="default",
        args=("run-1", "cfg", str(root)), get_status=lambda: JobStatus.STARTED,
    ))
    status = deval_module._lookup_job_status(object(), "job-1", "run-1", "cfg", root)
    templates = Path(deval_module.__file__).parents[1] / "templates"
    environment = Environment(loader=ChoiceLoader([
        DictLoader({"base_pure.htm": "{% block body %}{% endblock %}"}),
        FileSystemLoader(str(templates)),
    ]))
    html = environment.get_template("reports/deval_loading.htm").render(
        job_status=status, job_id="job-1", runid="run-1", config="cfg", refresh_url="/retry"
    )
    assert 'data-state="started">STARTED</div>' in html
    assert "JobStatus" not in html


@pytest.mark.parametrize("active", [False, True])
def test_deval_rerun_bypasses_stale_html_once(monkeypatch, tmp_path, active):
    import os

    root = tmp_path / "_pups" / "scenario"
    ctx = SimpleNamespace(active_root=root, run_root=tmp_path, config="cfg", pup_relpath="scenario")
    output = root / "export/WEPPcloudR/deval_run-1.htm"
    output.parent.mkdir(parents=True)
    output.write_text("previous results")
    os.utime(output, (1, 1))
    table = root / "wepp/output/interchange/totalwatsed3.parquet"
    table.parent.mkdir(parents=True)
    table.write_bytes(b"second run")
    calls = []
    status = "started" if active else "finished"
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_: ctx)
    monkeypatch.setattr(deval_module, "authorize", lambda *_: None)
    monkeypatch.setattr(deval_module, "_ensure_interchange", lambda *_: None)
    monkeypatch.setattr(deval_module, "redis_connection_kwargs", lambda *_: {})
    monkeypatch.setattr(deval_module.redis, "Redis", _RedisContext)
    monkeypatch.setattr(deval_module, "_resolve_prep", lambda _: SimpleNamespace(get_rq_job_id=lambda _: "old"))
    monkeypatch.setattr(deval_module, "_lookup_job_status", lambda *_: status)
    monkeypatch.setattr(deval_module, "_enqueue_deval_job",
                        lambda *_, skip_cache: calls.append(skip_cache) or ("new", "queued"))
    monkeypatch.setattr(deval_module, "url_for_run", lambda *_, **kw: kw["pup"])
    monkeypatch.setattr(deval_module, "url_for", lambda *_, **kw: kw["job_id"])
    monkeypatch.setattr(deval_module, "render_template", lambda *_, **kw: kw["job_id"])

    app = Flask(__name__)
    with app.test_request_context("/runs/run-1/cfg/report/deval_details?pup=scenario"):
        response = unwrap(deval_module.deval_details)("run-1", "cfg")
        assert response.status_code == 202
        assert response.data == (b"old" if active else b"new")
        assert calls == ([] if active else [True])
        assert output.read_text() == "previous results"

        status = "finished"
        output.write_text("current results")
        (root / "catalog.json").write_text("unrelated")
        response = unwrap(deval_module.deval_details)("run-1", "cfg")
        assert response.status_code == 200
        assert response.data == b"current results"
        assert calls == ([] if active else [True])


def test_deval_rechecks_open_html_after_lookup(monkeypatch, tmp_path):
    import os

    ctx = SimpleNamespace(active_root=tmp_path, run_root=tmp_path, config="cfg", pup_relpath=None)
    output = tmp_path / "export/WEPPcloudR/deval_run-1.htm"
    output.parent.mkdir(parents=True)
    output.write_text("old contents")
    os.utime(output, (1, 1))

    def lookup(*args, **kwargs):
        source = tmp_path / "wepp/output/interchange/chanwb.parquet"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"new output")
        return "old", "finished"

    calls = []
    monkeypatch.setattr(deval_module, "load_run_context", lambda *_: ctx)
    monkeypatch.setattr(deval_module, "authorize", lambda *_: None)
    monkeypatch.setattr(deval_module, "_ensure_interchange", lambda *_: None)
    monkeypatch.setattr(deval_module, "_determine_job", lookup)
    monkeypatch.setattr(deval_module, "_enqueue_deval_job",
                        lambda *_, skip_cache: calls.append(skip_cache) or ("new", "queued"))
    monkeypatch.setattr(deval_module, "url_for_run", lambda *_, **kw: "/report")
    monkeypatch.setattr(deval_module, "url_for", lambda *_, **kw: "/job")
    monkeypatch.setattr(deval_module, "render_template", lambda *_, **kw: kw["job_id"])
    with Flask(__name__).test_request_context("/runs/run-1/cfg/report/deval_details"):
        response = unwrap(deval_module.deval_details)("run-1", "cfg")
    assert response.status_code == 202
    assert response.data == b"new"
    assert calls == [True]
