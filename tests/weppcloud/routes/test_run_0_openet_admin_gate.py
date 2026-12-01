from __future__ import annotations

import importlib
import inspect
import json
import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from werkzeug.exceptions import Forbidden

pytest.importorskip("flask")
from flask import Flask, render_template

pytestmark = pytest.mark.routes


class _RoleUser:
    def __init__(self, roles: set[str] | None = None) -> None:
        self._roles = set(roles or set())
        self.is_authenticated = True

    def has_role(self, role: str) -> bool:
        return role in self._roles


class _BrokenAshRon(SimpleNamespace):
    @property
    def has_ash_results(self) -> bool:  # pragma: no cover - should never be touched
        raise FileNotFoundError("ash.nodb missing for stale ash mod")


@pytest.fixture()
def run0_module(monkeypatch):
    module = importlib.reload(importlib.import_module("wepppy.weppcloud.routes.run_0.run_0_bp"))
    from flask import has_request_context
    from werkzeug.local import LocalProxy
    from wepppy.weppcloud.utils import feature_access_flask as feature_web
    from wepppy.weppcloud.utils.feature_access import VerifiedPrincipal
    def principal():
        user = module.current_user
        if isinstance(user, LocalProxy) and not has_request_context():
            return VerifiedPrincipal()
        roles = frozenset(role for role in ("Root", "Dev", "Admin", "PowerUser") if user and user.has_role(role))
        return VerifiedPrincipal("human", 1, roles)
    monkeypatch.setattr(feature_web, "current_principal", principal)
    monkeypatch.setattr(feature_web._FlaskStore, "membership", lambda *args, **kwargs: (False, False))
    return module


@pytest.fixture()
def run0_client(run0_module):
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="run0-openet-test")
    app.register_blueprint(run0_module.run_0_bp)
    with app.test_client() as client:
        yield client, run0_module


@pytest.fixture()
def run0_template_app(run0_module):
    template_dir = Path(run0_module.__file__).resolve().parent / "templates"
    app = Flask(__name__, template_folder=str(template_dir))
    app.config.update(TESTING=True, SECRET_KEY="run0-openet-template-test")
    return app


def _bootstrap_context(user_roles: set[str]) -> dict:
    user = _RoleUser(user_roles)
    openet_admin_enabled = bool({"Dev", "Root"} & user_roles)
    allow_debris_flow = bool({"PowerUser", "Admin", "Root"} & user_roles)
    return {
        "ron": SimpleNamespace(
            mods=["openet_ts"],
            boundary=None,
            runid="run-1",
            config_stem="cfg",
            readonly=False,
            cellsize=30,
            center0=[-117.0, 46.0],
            zoom0=10,
            has_sbs=False,
            has_dem=False,
            has_ash_results=False,
        ),
        "site_prefix": "/weppcloud",
        "current_user": user,
        "user": user,
        "current_ttl": None,
        "rq_job_ids": {},
        "playwright_load_all": False,
        "openet_admin_enabled": openet_admin_enabled,
        "allow_debris_flow": allow_debris_flow,
        "watershed": SimpleNamespace(
            has_channels=False,
            has_subcatchments=False,
            has_outlet=False,
            delineation_backend_is_wbt=True,
        ),
        "landuse": SimpleNamespace(has_landuse=False, mode="none", single_selection=False),
        "soils": SimpleNamespace(soil_summary_ready=False, mode="none", single_dbselection=False),
        "climate": SimpleNamespace(
            precip_scaling_mode=None,
            has_station=False,
            has_climate=False,
            has_observed=False,
        ),
        "observed": SimpleNamespace(results=None),
        "rangeland_cover": SimpleNamespace(has_covers=False),
        "wepp": SimpleNamespace(
            has_run=False,
            dss_export_mode=0,
            has_dss_zip=False,
            bootstrap_enabled=False,
            job_id=None,
            job_key=None,
        ),
        "bootstrap_admin_disabled": False,
        "bootstrap_is_anonymous": True,
        "omni_has_ran_scenarios": False,
        "omni_has_ran_contrasts": False,
        "omni": None,
        "rhem": SimpleNamespace(has_run=False),
        "ash": SimpleNamespace(ash_depth_mode=None),
        "disturbed": SimpleNamespace(sbs_mode=0, uniform_severity=None),
        "baer": None,
        "toc_task_emojis": {},
        "disabled_controllers": [],
        "show_landuse_modify": False,
    }


def _extract_openet_flag(js_text: str) -> str:
    match = re.search(r'"openet_ts"\s*:\s*(true|false)', js_text)
    assert match is not None
    return match.group(1)


def _extract_mod_flag(js_text: str, flag_name: str) -> str:
    match = re.search(rf'"{re.escape(flag_name)}"\s*:\s*(true|false)', js_text)
    assert match is not None
    return match.group(1)


def test_run_authority_error_page_carries_diagnostic_code_details_and_id(
    run0_template_app,
    run0_module,
) -> None:
    with run0_template_app.test_request_context("/runs/run-1/cfg/"):
        response = run0_module._render_run_authority_error_page(
            "run-1",
            "cfg",
            status=409,
            code="capability_authority_invalid",
            details="partial schema-v3 graph",
        )

    body = response.get_data(as_text=True)
    assert response.status_code == 409
    assert "capability_authority_invalid" in body
    assert "partial schema-v3 graph" in body
    assert re.search(r"Error ID: <code>[0-9a-f]{32}</code>", body)


def test_run_page_classifies_live_graph_failure_as_registry_503(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import wepppy.nodb.config_builder.resolver as builder_resolver_module
    from wepppy.nodb.locales.capability_graph import CapabilityGraphError

    client, module = run0_client

    class LegacyConfig:
        def config_get_bool(self, _section, _option, default=False):
            return default

        def config_get_raw(self, section, option, default=None):
            if (section, option) == ("general", "locales"):
                return '["us"]'
            return default

        def config_get_list(self, section, option, default=None):
            if (section, option) == ("general", "locales"):
                return ["us"]
            return default

    monkeypatch.setattr(module, "authorize", lambda *_args: None)
    monkeypatch.setattr(
        builder_resolver_module,
        "build_locale_capability_graph",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            CapabilityGraphError("live provider graph failed validation")
        ),
    )
    monkeypatch.setattr(
        module,
        "_build_runs0_context",
        lambda *_args: module.resolve_run_capability_authority(LegacyConfig()),
    )

    response = client.get(
        "/runs/run-1/cfg/?skip_migration_check=true"
    )

    assert response.status_code == 503
    body = response.get_data(as_text=True)
    assert "builder_registry_error" in body
    assert "live provider graph failed validation" in body
    assert response.headers["Retry-After"] == "5"


@pytest.mark.parametrize("invalid_profile", [True, False])
def test_run_error_summary_keeps_trace_and_scopes_subsoil_guidance(
    run0_client, monkeypatch, invalid_profile,
):
    from wepppy.eu.soils.esdac.subsoil import validate_subsoil_profile

    client, module = run0_client

    def fail_context(*_args):
        if invalid_profile:
            validate_subsoil_profile({"clay": 25})
        raise ValueError("Unrelated render failure")

    monkeypatch.setattr(module, "authorize", lambda *_args: None)
    monkeypatch.setattr(module, "exception_factory", lambda **_kwargs: None)
    monkeypatch.setattr(module, "_build_runs0_context", fail_context)

    response = client.get("/runs/run-1/eu-disturbed/?skip_migration_check=true")
    body = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "Traceback (most recent call last)" in body
    assert "fail_context" in body
    summary, trace = body.split('<pre class="stacktrace">')
    assert ("ask them to repair the saved profile" in summary) == invalid_profile
    assert ("Supply all six ESDAC subsoil defaults together." if invalid_profile
            else "Unrelated render failure") in trace


def test_partial_landuse_on_current_schema_leaves_run_page_accessible(
    run0_client, monkeypatch, tmp_path,
):
    from wepppy.nodb.version import CURRENT_VERSION, VERSION_FILENAME

    client, module = run0_client
    (tmp_path / VERSION_FILENAME).write_text(str(CURRENT_VERSION))
    (tmp_path / 'landuse.nodb').write_text(json.dumps({
        'domlc_d': {'102': '25', '103': '24'},
        'managements': {'21': {'py/object': 'ManagementSummary'}},
    }))
    monkeypatch.setattr(module, 'get_wd', lambda runid: str(tmp_path))
    monkeypatch.setattr(module, 'authorize', lambda *_args: None)
    monkeypatch.setattr(module, '_build_runs0_context', lambda *_args: {})
    monkeypatch.setattr(module, 'render_template', lambda template, **context: template)

    response = client.get('/runs/run-1/cfg/')

    assert response.status_code == 200
    assert response.get_data(as_text=True) == 'runs0_pure.htm'


def test_run_page_authorization_denial_precedes_summary_context(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, module = run0_client
    context_called = False

    def deny_authorization(*_args) -> None:
        raise Forbidden()

    def forbidden_context(*_args, **_kwargs):
        nonlocal context_called
        context_called = True
        raise AssertionError("run context must not load before authorization")

    monkeypatch.setattr(module, "authorize", deny_authorization)
    monkeypatch.setattr(module, "_build_runs0_context", forbidden_context)

    with client.application.test_request_context(
        "/runs/run-1/config/?skip_migration_check=true"
    ):
        with pytest.raises(Forbidden):
            inspect.unwrap(module.runs0)("run-1", "config")

    assert context_called is False


@pytest.mark.parametrize("owner_lookup", ["empty", "error"])
def test_migration_page_fails_closed_without_confirmed_owner(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    owner_lookup: str,
) -> None:
    client, module = run0_client
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    captured: dict[str, object] = {}

    monkeypatch.setattr(module, "authorize", lambda runid, config: None)
    monkeypatch.setattr(module, "get_wd", lambda runid: str(run_dir))
    monkeypatch.setattr(module, "_exists", lambda path: True)
    monkeypatch.setattr(
        module.Ron,
        "getInstance",
        lambda wd: SimpleNamespace(readonly=False),
    )

    from wepppy.tools.migrations import runner
    from wepppy.weppcloud import app as app_module

    monkeypatch.setattr(
        runner,
        "check_migrations_needed",
        lambda wd: {
            "needs_migration": True,
            "migrations": [
                {
                    "name": "nodb_version",
                    "description": "Update version",
                    "would_apply": True,
                    "message": "Required",
                }
            ],
        },
    )
    if owner_lookup == "error":
        monkeypatch.setattr(
            app_module,
            "get_run_owners",
            lambda runid: (_ for _ in ()).throw(RuntimeError("owner lookup failed")),
        )
    else:
        monkeypatch.setattr(app_module, "get_run_owners", lambda runid: [])

    def _capture_template(template_name: str, **context):
        captured.update(context)
        return "migration page"

    monkeypatch.setattr(module, "render_template", _capture_template)

    response = client.get("/runs/run-1/cfg/migrate")

    assert response.status_code == 200
    assert captured["is_owner"] is False
    assert captured["can_migrate"] is False


def test_ag_fields_preflight_contract_uses_corn_emoji(run0_module) -> None:
    assert run0_module.TOC_TASK_ANCHOR_TO_TASK["#ag-fields"] is run0_module.TaskEnum.run_ag_fields
    assert run0_module.TOC_TASK_EMOJI_MAP["#ag-fields"] == "🌽"
    assert run0_module.TaskEnum.run_ag_fields.label() == "Run Agricultural Fields"

    preflight_source = (
        Path(run0_module.__file__).resolve().parents[2] / "static" / "js" / "preflight.js"
    ).read_text(encoding="utf-8")
    assert '"ag_fields": \'a[href="#ag-fields"]\'' in preflight_source


def test_call_landuse_with_stale_mapping_recovery_retries_once(run0_template_app, run0_module) -> None:
    class DummyLanduse:
        def __init__(self) -> None:
            self.custom_mapping_relpath = "landuse/landuse_user_defined_mapping.json"

        def _clear_stale_system_custom_mapping_reference(self, relpath: str) -> bool:
            assert relpath == "landuse/landuse_user_defined_mapping.json"
            self.custom_mapping_relpath = None
            return True

    landuse = DummyLanduse()
    attempts = {"count": 0}

    def producer():
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise run0_module.LanduseCustomMappingError(
                "Configured landuse custom mapping file is missing: landuse/landuse_user_defined_mapping.json",
                code="LANDUSE_CUSTOM_MAP_MISSING",
                details={"custom_mapping_relpath": "landuse/landuse_user_defined_mapping.json"},
            )
        return {"options": []}

    with run0_template_app.app_context():
        payload = run0_module._call_landuse_with_stale_mapping_recovery(landuse, producer)

    assert payload == {"options": []}
    assert attempts["count"] == 2
    assert landuse.custom_mapping_relpath is None


def test_call_landuse_with_stale_mapping_recovery_raises_non_system_paths(
    run0_template_app,
    run0_module,
) -> None:
    class DummyLanduse:
        custom_mapping_relpath = "landuse/custom-map.json"

    landuse = DummyLanduse()

    def producer():
        raise run0_module.LanduseCustomMappingError(
            "Configured landuse custom mapping file is missing: landuse/custom-map.json",
            code="LANDUSE_CUSTOM_MAP_MISSING",
            details={"custom_mapping_relpath": "landuse/custom-map.json"},
        )

    with run0_template_app.app_context():
        with pytest.raises(run0_module.LanduseCustomMappingError):
            run0_module._call_landuse_with_stale_mapping_recovery(landuse, producer)


def test_call_landuse_with_stale_mapping_recovery_retries_on_stale_write_for_system_path(
    run0_template_app,
    run0_module,
) -> None:
    class DummyLanduse:
        def __init__(self) -> None:
            self.custom_mapping_relpath = "landuse/landuse_user_defined_mapping.json"

        def _clear_stale_system_custom_mapping_reference(self, relpath: str) -> bool:
            assert relpath == "landuse/landuse_user_defined_mapping.json"
            self.custom_mapping_relpath = None
            return True

    landuse = DummyLanduse()
    attempts = {"count": 0}

    def producer():
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise run0_module.NoDbStaleWriteError("stale NoDb write rejected")
        return {"options": []}

    with run0_template_app.app_context():
        payload = run0_module._call_landuse_with_stale_mapping_recovery(landuse, producer)

    assert payload == {"options": []}
    assert attempts["count"] == 2
    assert landuse.custom_mapping_relpath is None


def test_call_landuse_with_stale_mapping_recovery_raises_stale_write_for_non_system_path(
    run0_template_app,
    run0_module,
) -> None:
    class DummyLanduse:
        custom_mapping_relpath = "landuse/custom-map.json"

    landuse = DummyLanduse()

    def producer():
        raise run0_module.NoDbStaleWriteError("stale NoDb write rejected")

    with run0_template_app.app_context():
        with pytest.raises(run0_module.NoDbStaleWriteError):
            run0_module._call_landuse_with_stale_mapping_recovery(landuse, producer)


def test_view_mod_section_openet_denied_for_non_dev(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, module = run0_client
    monkeypatch.setattr(
        module,
        "_feature_role_enabled",
        lambda mod_name, *, playwright_load_all: False if mod_name == "openet_ts" else True,
    )

    response = client.get("/runs/run-1/cfg/view/mod/openet_ts")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["error"]["message"] == "OpenET Time Series is restricted to Dev users"


def test_view_mod_section_openet_allows_dev(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, module = run0_client
    monkeypatch.setattr(
        module,
        "_feature_role_enabled",
        lambda mod_name, *, playwright_load_all: True,
    )
    monkeypatch.setattr(
        module,
        "_build_runs0_context",
        lambda runid, config, playwright_load_all=False: {
            "mod_visibility": {"openet_ts": True},
            "dummy": True,
        },
    )

    render_calls: list[str] = []

    def fake_render(template_name: str, **_kwargs) -> str:
        render_calls.append(template_name)
        return f"<{template_name}>"

    monkeypatch.setattr(module, "render_template", fake_render)

    response = client.get("/runs/run-1/cfg/view/mod/openet_ts")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "openet_ts"
    assert render_calls == [
        "controls/openet_ts_pure.htm",
        "run_0/mod_section_wrapper.htm",
    ]


@pytest.mark.parametrize(
    ("roles", "allowed"),
    [
        (set(), True),
        ({"PowerUser"}, True),
        ({"Admin"}, True),
        ({"Dev"}, True),
        ({"Root"}, True),
    ],
)
def test_view_mod_section_omni_contrasts_shares_readonly_views(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
    roles: set[str],
    allowed: bool,
) -> None:
    client, module = run0_client
    monkeypatch.setattr(module, "current_user", _RoleUser(roles))
    monkeypatch.setattr(
        module,
        "_build_runs0_context",
        lambda runid, config, playwright_load_all=False: {
            "mod_visibility": {"omni_contrasts": True},
        },
    )
    monkeypatch.setattr(module, "render_template", lambda template_name, **kwargs: template_name)

    response = client.get("/runs/run-1/cfg/view/mod/omni_contrasts")
    payload = response.get_json()

    if allowed:
        assert payload["Content"]["mod"] == "omni_contrasts"
    else:
        assert payload["error"]["message"] == "Omni Contrasts is restricted to Dev users"


def test_view_mod_section_omni_contrasts_rejects_inactive_legacy_state(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, module = run0_client
    monkeypatch.setattr(module, "current_user", _RoleUser({"Dev"}))
    monkeypatch.setattr(
        module,
        "_build_runs0_context",
        lambda runid, config, playwright_load_all=False: {
            "mod_visibility": {"omni_contrasts": False},
        },
    )

    response = client.get("/runs/run-1/cfg/view/mod/omni_contrasts")

    assert response.get_json()["error"]["message"] == "Module is not enabled for this run"


def test_view_mod_section_geneva_renders_module_template(
    run0_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, module = run0_client
    monkeypatch.setattr(
        module,
        "_build_runs0_context",
        lambda runid, config, playwright_load_all=False: {
            "mod_visibility": {"geneva": True},
            "dummy": True,
        },
    )

    render_calls: list[str] = []

    def fake_render(template_name: str, **_kwargs) -> str:
        render_calls.append(template_name)
        return f"<{template_name}>"

    monkeypatch.setattr(module, "render_template", fake_render)

    response = client.get("/runs/run-1/cfg/view/mod/geneva")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["Content"]["mod"] == "geneva"
    assert render_calls == [
        "controls/geneva_pure.htm",
        "run_0/mod_section_wrapper.htm",
    ]


def test_run_page_bootstrap_openet_flag_false_for_non_dev(run0_template_app) -> None:
    context = _bootstrap_context(set())
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_openet_flag(js) == "false"


@pytest.mark.parametrize("enabled", [False, True])
def test_run_page_bootstrap_gates_landuse_modify_on_rendered_capability(
    run0_template_app, enabled: bool
) -> None:
    context = _bootstrap_context(set())
    context["show_landuse_modify"] = enabled

    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    expected = "true" if enabled else "false"
    assert re.search(rf'"landuseModifyEnabled"\s*:\s*{expected}', js)
    assert "if (context.ui && context.ui.landuseModifyEnabled)" in js


def test_run_page_bootstrap_openet_flag_true_for_dev(run0_template_app) -> None:
    context = _bootstrap_context({"Dev"})
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_openet_flag(js) == "true"


def test_run_page_bootstrap_openet_flag_true_for_root(run0_template_app) -> None:
    context = _bootstrap_context({"Root"})
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_openet_flag(js) == "true"


def test_run_page_bootstrap_debris_flow_flag_false_for_non_power_roles(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["debris_flow"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_mod_flag(js, "debris_flow") == "false"


def test_run_page_bootstrap_debris_flow_flag_true_for_root(run0_template_app) -> None:
    context = _bootstrap_context({"Root"})
    context["ron"].mods = ["debris_flow"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_mod_flag(js, "debris_flow") == "true"


def test_run_page_bootstrap_debris_flow_flag_respects_show_debris_flow_false(run0_template_app) -> None:
    context = _bootstrap_context({"Root"})
    context["ron"].mods = ["debris_flow"]
    context["show_debris_flow"] = False
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    assert _extract_mod_flag(js, "debris_flow") == "false"


def test_run_page_bootstrap_uses_shared_bootstrap_observability_notifier(run0_template_app) -> None:
    context = _bootstrap_context(set())
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert "window.WCBootstrapObservability || null" in js
    assert "createBootstrapErrorNotifier" in js
    assert "notifier.notify(summary, err, meta);" in js
    assert "function resolveBootstrapNotifier()" in js
    assert "recorderFactory" in js
    assert "bootstrapFallbackErrorKeys" in js
    assert "function sanitizeDiagnosticLine(line)" not in js


def test_run_page_bootstrap_uses_helper_caps_and_fallback_dedupe_for_bootstrap_errors(run0_template_app) -> None:
    context = _bootstrap_context(set())
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert "MAX_BOOTSTRAP_RECORDER_EVENTS = 8" in js
    assert "maxRecorderEvents: MAX_BOOTSTRAP_RECORDER_EVENTS" in js
    assert "bootstrapFallbackErrorKeys[fallbackKey]" in js
    assert "bootstrapRecorderEventCount" not in js
    assert "bootstrapCommandBarState" not in js
    assert "helper.bootstrapMany(entries, context);" not in js
    assert "helper.bootstrapManyBestEffort(entries, context" in js
    assert "helper.bootstrap(entry.controller, entry.name, context);" in js
    assert "function sanitizeBootstrapFallbackLine(line)" in js
    assert "access_token" in js


def test_run_page_bootstrap_fallback_sanitizer_redacts_runtime_samples(run0_template_app) -> None:
    context = _bootstrap_context(set())
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    function_match = re.search(
        r"function sanitizeBootstrapFallbackLine\(line\)\s*\{[\s\S]*?return text;\n\s*\}",
        js,
    )
    assert function_match is not None

    node_script = f"""
{function_match.group(0)}
const samples = [
  'authorization Bearer abc.def.ghi',
  'Bearer xyz.123',
  'x-api-key: top-secret',
  'x-auth-token=token-123',
  '{{"access_token":"abc123","refresh_token":"def456"}}',
  'cookie=sessionid=abc',
  '/path?token=abc123'
];
const sanitized = samples.map((line) => sanitizeBootstrapFallbackLine(line));
if (sanitized[0].includes('abc.def.ghi')) process.exit(1);
if (sanitized[1].includes('xyz.123')) process.exit(1);
if (sanitized[2].includes('top-secret')) process.exit(1);
if (sanitized[3].includes('token-123')) process.exit(1);
if (sanitized[4].includes('abc123') || sanitized[4].includes('def456')) process.exit(1);
if (sanitized[5].includes('sessionid=abc')) process.exit(1);
if (sanitized[6].includes('token=abc123')) process.exit(1);
"""
    subprocess.run(["node", "-e", node_script], check=True, capture_output=True, text=True)


def test_playwright_load_all_requires_test_support_flag(run0_template_app, run0_module, monkeypatch) -> None:
    monkeypatch.setattr(run0_module, "current_user", _RoleUser({"Admin"}))
    with run0_template_app.test_request_context("/runs/run-1/cfg/?playwright_load_all=true"):
        assert run0_module._playwright_load_all_enabled() is False


def test_playwright_load_all_requires_admin_role(run0_template_app, run0_module, monkeypatch) -> None:
    run0_template_app.config["TEST_SUPPORT_ENABLED"] = True
    monkeypatch.setattr(run0_module, "current_user", _RoleUser(set()))
    with run0_template_app.test_request_context("/runs/run-1/cfg/?playwright_load_all=true"):
        assert run0_module._playwright_load_all_enabled() is False


def test_playwright_load_all_enabled_for_admin_in_test_support(
    run0_template_app,
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run0_template_app.config["TEST_SUPPORT_ENABLED"] = True
    monkeypatch.setattr(run0_module, "current_user", _RoleUser({"Admin"}))
    with run0_template_app.test_request_context("/runs/run-1/cfg/?playwright_load_all=true"):
        assert run0_module._playwright_load_all_enabled() is True


def test_build_runs0_context_does_not_elevate_debris_with_test_support_flag(run0_module) -> None:
    source = Path(run0_module.__file__).read_text(encoding="utf-8")
    allow_block = re.search(
        r"allow_debris_flow\s*=\s*\((?:.|\n)*?\)\n\s*show_debris_flow",
        source,
    )
    assert allow_block is not None
    assert "TEST_SUPPORT_ENABLED" not in allow_block.group(0)


def test_build_runs0_context_gates_ag_fields_by_registry_role(run0_module) -> None:
    source = Path(run0_module.__file__).read_text(encoding="utf-8")
    visibility_block = re.search(
        r"show_ag_fields\s*=\s*\((?:.|\n)*?\)\n\s*allow_debris_flow",
        source,
    )

    assert visibility_block is not None
    assert '_feature_role_enabled("ag_fields"' in visibility_block.group(0)
    assert "'ag_fields' in mods_list" in visibility_block.group(0)


def test_wepp_options_offer_live_releases_and_preserve_saved_legacy_display(run0_module, monkeypatch):
    config = SimpleNamespace(wepp_bin="wepp_stored_only")
    monkeypatch.setattr(run0_module, "project_wepp_binary_options", lambda _config, **_kw: ("wepp_260803", "wepp_261010"))
    options, disabled = run0_module._wepp_binary_options(config, "wbt")
    assert options == [("wepp_260803", "wepp_260803"), ("wepp_261010", "wepp_261010"), ("wepp_stored_only", "wepp_stored_only")]
    assert disabled == ["wepp_stored_only"]


def test_ordinary_legacy_wepp_options_keep_provider_choices(run0_module, monkeypatch):
    config = SimpleNamespace(wepp_bin="old")
    monkeypatch.setattr(run0_module, "project_wepp_binary_options", lambda _config, **_kw: None)
    monkeypatch.setattr(run0_module, "get_linux_wepp_bin_opts", lambda: ["old", "new"])
    assert run0_module._wepp_binary_options(config) == ([("old", "old"), ("new", "new")], [])


def test_empty_governed_choices_do_not_fall_back_to_legacy_provider(run0_module, monkeypatch):
    config = SimpleNamespace(wepp_bin="saved")
    monkeypatch.setattr(run0_module, "project_wepp_binary_options", lambda _config, **_kw: ())
    def forbidden():
        pytest.fail("No compatible choices must not broaden to all executables")
    monkeypatch.setattr(run0_module, "get_linux_wepp_bin_opts", forbidden)
    assert run0_module._wepp_binary_options(config) == ([("saved", "saved")], ["saved"])


def test_landuse_method_modes_use_current_authorized_dataset(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    authority = SimpleNamespace(
        defaults={"landuse_dataset": "nlcd-2019"},
        landuse_datasets=("nlcd-2019", "corine-2018"),
    )
    landuse = SimpleNamespace(
        nlcd_db="eu/CORINE_LandCover/2018",
        mode=SimpleNamespace(value=0, __int__=lambda self: self.value),
    )
    descriptor = SimpleNamespace(catalog_id="corine-2018")
    selected: list[str] = []
    monkeypatch.setattr(
        run0_module,
        "landuse_capability_modes",
        lambda _landuse, dataset, _representation: selected.append(dataset)
        or frozenset({4}),
    )

    modes = run0_module._landuse_method_modes_for_current(
        authority, landuse, "single-ofe", descriptor
    )

    assert modes == frozenset({4})
    assert selected == ["corine-2018"]


def test_landuse_method_modes_preserve_only_outside_axis_current_mode(
    run0_module,
) -> None:
    authority = SimpleNamespace(
        defaults={"landuse_dataset": "nlcd-2019"},
        landuse_datasets=("nlcd-2019",),
    )
    landuse = SimpleNamespace(nlcd_db="retired/runtime", mode=4)

    modes = run0_module._landuse_method_modes_for_current(
        authority, landuse, "single-ofe", None
    )

    assert modes == frozenset({4})


@pytest.mark.parametrize(
    (
        "mods",
        "has_omni_state",
        "authorized",
        "is_omni_child",
        "expected",
    ),
    [
        ({"omni", "treatments"}, True, True, False, False),
        ({"omni", "treatments", "omni_contrasts"}, True, True, False, True),
        ({"omni_contrasts"}, False, True, False, False),
        ({"omni_contrasts"}, True, True, False, False),
        ({"omni", "treatments", "omni_contrasts"}, True, False, False, False),
        ({"omni", "treatments", "omni_contrasts"}, True, True, True, False),
    ],
)
def test_omni_contrasts_visibility_behavior_matrix(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
    mods: set[str],
    has_omni_state: bool,
    authorized: bool,
    is_omni_child: bool,
    expected: bool,
) -> None:
    monkeypatch.setattr(
        run0_module,
        "_feature_role_enabled",
        lambda mod_name, *, playwright_load_all: authorized,
    )

    visible = run0_module._omni_contrasts_visible(
        mods,
        object() if has_omni_state else None,
        is_omni_child=is_omni_child,
        playwright_load_all=False,
    )

    assert visible is expected


def test_run_page_bootstrap_serializes_wepp_controller_job_id(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["wepp"].job_id = "wepp-job-42"
    context["wepp"].job_key = "run_wepp_watershed_rq"
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert re.search(
        r'"wepp"\s*:\s*\{\s*"job_id"\s*:\s*"wepp-job-42"\s*,\s*"job_key"\s*:\s*"run_wepp_watershed_rq"\s*\}',
        js,
    )


def test_run_page_bootstrap_rusle_flag_false_without_disturbed(run0_template_app) -> None:
    context = _bootstrap_context({"Admin"})
    context["ron"].mods = ["rusle"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "rusle") == "false"


def test_run_page_bootstrap_rusle_flag_true_with_disturbed(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["rusle", "disturbed"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "rusle") == "true"


def test_run_page_bootstrap_rusle_flag_respects_show_rusle_false(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["rusle", "disturbed"]
    context["show_rusle"] = False
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "rusle") == "false"


def test_run_page_bootstrap_rusle_flag_false_for_topaz_backend(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["rusle", "disturbed"]
    context["watershed"].delineation_backend_is_wbt = False
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "rusle") == "false"


def test_run_page_bootstrap_ash_flag_false_when_show_ash_context_false(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["ash"]
    context["show_ash"] = False
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "ash") == "false"


def test_run_page_bootstrap_ash_missing_nodb_does_not_raise(run0_template_app) -> None:
    context = _bootstrap_context(set())
    ron_payload = dict(vars(context["ron"]))
    ron_payload.pop("has_ash_results", None)
    ron_payload["mods"] = ["ash"]
    context["ron"] = _BrokenAshRon(**ron_payload)
    context["ash"] = None

    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "ash") == "false"


def test_run_page_bootstrap_roads_flag_true_when_enabled(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["roads"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "roads") == "true"


def test_run_page_bootstrap_geneva_flag_true_when_enabled(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["geneva"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "geneva") == "true"
    assert re.search(
        r'"geneva"\s*:\s*\{\s*"stateAuthority"\s*:\s*"rq_engine"\s*\}',
        js,
    )


def test_run_page_bootstrap_ag_fields_flag_true_when_enabled(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["ag_fields"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "ag_fields") == "true"
    assert 'add("agFields", typeof AgFields !== "undefined" ? AgFields : null)' in js


def test_run_page_bootstrap_omni_scenarios_does_not_activate_contrasts(
    run0_template_app,
) -> None:
    context = _bootstrap_context({"Dev"})
    context["ron"].mods = ["omni", "treatments"]
    context["show_omni"] = True
    context["show_omni_contrasts"] = False
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "omni") == "true"
    assert _extract_mod_flag(js, "omni_contrasts") == "false"


def test_run_page_bootstrap_omni_contrasts_uses_own_active_flag(
    run0_template_app,
) -> None:
    context = _bootstrap_context({"Dev"})
    context["ron"].mods = ["omni", "treatments", "omni_contrasts"]
    context["show_omni"] = True
    context["show_omni_contrasts"] = True
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "omni_contrasts") == "true"
    assert 'if (modFlags.omni_contrasts)' in js


@pytest.mark.parametrize("has_omni_state", [False, True])
def test_run_page_bootstrap_hides_legacy_contrasts_without_omni_prerequisite(
    run0_template_app,
    has_omni_state: bool,
) -> None:
    context = _bootstrap_context({"Dev"})
    context["ron"].mods = ["omni_contrasts"]
    context["omni"] = SimpleNamespace(has_ran_contrasts=True) if has_omni_state else None
    context["omni_has_ran_contrasts"] = True
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "omni_contrasts") == "false"
    assert js.count('"hasRanContrasts": false') == 2


@pytest.mark.parametrize(
    ("roles", "is_omni_child"),
    [(set(), False), ({"Dev"}, True)],
)
def test_run_page_bootstrap_omitted_visibility_fails_closed_for_role_or_child(
    run0_template_app,
    roles: set[str],
    is_omni_child: bool,
) -> None:
    context = _bootstrap_context(roles)
    context["ron"].mods = ["omni", "treatments", "omni_contrasts"]
    context["omni"] = SimpleNamespace(has_ran_contrasts=True)
    context["omni_has_ran_contrasts"] = True
    context["is_omni_child"] = is_omni_child
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "omni_contrasts") == "false"
    assert js.count('"hasRanContrasts": false') == 2


def test_run_page_bootstrap_features_export_flag_true_when_enabled(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].mods = ["features_export"]
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert _extract_mod_flag(js, "features_export") == "true"


def test_features_export_catalog_payload_builds_from_catalog(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_catalog = SimpleNamespace(
        metadata=SimpleNamespace(
            catalog_version="2026.03.26",
            schema_version="1",
            updated_at_utc="2026-03-26T00:00:00Z",
            owner="wepppy",
            status="active",
            allowed_locator_kinds=("nodb_ref", "relpath", "path_template"),
            temporal_modes=("annual_average", "yearly", "event"),
            event_selectors=("date", "return_period"),
            path_template_vars={"scope_root": "output"},
        ),
        layers=[
            SimpleNamespace(
                layer_id="watershed.subcatchments",
                family="watershed",
                scope_class="scope_invariant",
                temporal_supported_modes=(),
                raw={"geometry": {"type": "polygon"}},
            ),
            SimpleNamespace(
                layer_id="wepp.temporal.events",
                family="wepp_temporal",
                scope_class="scope_aware",
                temporal_supported_modes=("event",),
                raw={
                    "label": "return_period_events.parquet",
                    "geometry": {"type": "polygon"},
                },
            ),
            SimpleNamespace(
                layer_id="agfields.metrics.field",
                family="agfields_metrics",
                scope_class="scope_invariant",
                temporal_supported_modes=("annual_average",),
                raw={"geometry": {"type": "polygon"}},
            ),
        ],
    )
    monkeypatch.setattr(run0_module, "load_layer_catalog", lambda: fake_catalog)

    payload = run0_module._build_features_export_catalog_payload()

    assert payload["load_error"] is None
    assert payload["metadata"]["catalog_version"] == "2026.03.26"
    assert payload["family_order"][0] == "watershed"
    assert [layer["layer_id"] for layer in payload["layers"]] == [
        "watershed.subcatchments",
        "wepp.temporal.events",
        "agfields.metrics.field",
    ]
    wepp_events = next(
        layer for layer in payload["layers"] if layer["layer_id"] == "wepp.temporal.events"
    )
    assert wepp_events["label"] == "return_period_events.parquet"
    agfields = next(
        layer for layer in payload["layers"] if layer["layer_id"] == "agfields.metrics.field"
    )
    assert agfields["selector_requirements"] == ["agfields_auto_prep"]


def test_features_export_catalog_payload_prefers_discovered_columns(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_catalog = SimpleNamespace(
        metadata=SimpleNamespace(
            catalog_version="2026.03.26",
            schema_version="1",
            updated_at_utc="2026-03-26T00:00:00Z",
            owner="wepppy",
            status="active",
            allowed_locator_kinds=("nodb_ref", "relpath", "path_template"),
            temporal_modes=("annual_average", "yearly", "event"),
            event_selectors=("date", "return_period"),
            path_template_vars={"scope_root": "output"},
        ),
        layers=[
            SimpleNamespace(
                layer_id="wepp.summary.hillslopes",
                family="wepp_summary",
                scope_class="scope_aware",
                temporal_supported_modes=("annual_average", "yearly"),
                raw={
                    "geometry": {"type": "polygon", "feature_id_keys": ["TopazID"]},
                    "join": {"primary_key": "TopazID", "fallback_keys": []},
                    "sources": [],
                },
            )
        ],
    )
    monkeypatch.setattr(run0_module, "load_layer_catalog", lambda: fake_catalog)
    monkeypatch.setattr(
        run0_module,
        "_features_export_discover_layer_columns",
        lambda **kwargs: [
            {
                "column_id": "Runoff Volume",
                "label": "Runoff Volume",
                "display_unit": "m^3",
                "description": "Runoff volume exported from interchange schema.",
                "default_selected": True,
            }
        ],
    )

    payload = run0_module._build_features_export_catalog_payload("/tmp/features-export")
    layer = payload["layers"][0]

    assert [entry["column_id"] for entry in layer["columns"]] == ["TopazID", "Runoff Volume"]
    assert layer["columns"][1]["display_unit"] == "m^3"
    assert layer["columns"][1]["description"] == "Runoff volume exported from interchange schema."


def test_features_export_column_contract_dedupes_and_infers_units(run0_module) -> None:
    columns, required_columns = run0_module._features_export_column_contract(
        {
            "join": {"primary_key": "topaz_id", "fallback_keys": ["TopazID"]},
            "geometry": {"feature_id_keys": ["TopazID"]},
            "measures": {
                "required": ["baseflow_mm", "runoff_mm"],
                "optional": [{"key_aliases": ["sediment_yield_kg_ha"]}],
            },
        },
        discovered_columns=[
            {
                "column_id": "baseflow_mm",
                "label": "Baseflow",
                "display_unit": "mm",
                "description": "Groundwater baseflow depth",
            },
            {"column_id": "runoff_mm", "label": "Runoff", "display_unit": "mm"},
            {"column_id": "runoff_mm", "label": "Runoff duplicate", "display_unit": "mm"},
            {"column_id": "sediment_yield_kg_ha"},
        ],
    )

    column_ids = [entry["column_id"] for entry in columns]
    assert column_ids.count("baseflow_mm") == 1
    assert column_ids.count("runoff_mm") == 1

    by_id = {entry["column_id"]: entry for entry in columns}
    assert by_id["baseflow_mm"]["display_unit"] == "mm"
    assert by_id["baseflow_mm"]["description"] == "Groundwater baseflow depth"
    assert by_id["runoff_mm"]["display_unit"] == "mm"
    assert by_id["sediment_yield_kg_ha"]["display_unit"] == "kg/ha"
    assert required_columns == {"topaz_id"}


def test_features_export_parse_interchange_readme_extracts_column_docs(
    run0_module,
    tmp_path: Path,
) -> None:
    readme_path = tmp_path / "README.md"
    readme_path.write_text(
        """
### `loss_pw0.hill.parquet`

| Column | Type | Units | Description |
| --- | --- | --- | --- |
| Runoff Volume | double | m^3 | Annual runoff volume |
| Baseflow Volume | double | m^3 |  |
""".strip()
        + "\n",
        encoding="utf-8",
    )

    parsed = run0_module._features_export_parse_interchange_readme(readme_path)
    docs = parsed["loss_pw0.hill.parquet"]

    assert docs["exact"]["Runoff Volume"]["display_unit"] == "m^3"
    assert docs["exact"]["Runoff Volume"]["description"] == "Annual runoff volume"
    assert docs["match"]["runoffvolume"]["label"] == "Runoff Volume"


def test_features_export_catalog_payload_handles_catalog_load_failure(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise_catalog_load() -> None:
        raise RuntimeError("catalog unavailable")

    monkeypatch.setattr(run0_module, "load_layer_catalog", _raise_catalog_load)

    payload = run0_module._build_features_export_catalog_payload()

    assert payload["metadata"] == {}
    assert payload["layers"] == []
    assert payload["load_error"] == "Unable to load features export layer catalog."


def test_features_export_omni_selector_discovery_uses_sorted_non_hidden_dirs(
    run0_module,
    tmp_path: Path,
) -> None:
    scenarios_root = tmp_path / "_pups" / "omni" / "scenarios"
    contrasts_root = tmp_path / "_pups" / "omni" / "contrasts"
    (scenarios_root / "zeta").mkdir(parents=True)
    (scenarios_root / "Alpha").mkdir(parents=True)
    (scenarios_root / ".hidden").mkdir(parents=True)
    (scenarios_root / "not_a_dir.txt").write_text("skip", encoding="utf-8")
    (contrasts_root / "mulch").mkdir(parents=True)
    (contrasts_root / "control").mkdir(parents=True)

    scenarios, contrasts = run0_module._discover_features_export_omni_selectors(str(tmp_path))

    assert [row["id"] for row in scenarios] == ["Alpha", "zeta"]
    assert [row["id"] for row in contrasts] == ["control", "mulch"]


def test_features_export_swat_catalog_discovers_runs_tables_and_latest(
    run0_module,
    tmp_path: Path,
) -> None:
    run_001 = tmp_path / "swat" / "outputs" / "run_001" / "interchange"
    run_002 = tmp_path / "swat" / "outputs" / "run_002" / "interchange"
    run_001.mkdir(parents=True)
    run_002.mkdir(parents=True)

    (run_001 / "hru.parquet").write_text("hru", encoding="utf-8")
    (run_001 / "rch.parquet").write_text("rch", encoding="utf-8")
    (run_002 / "sub.parquet").write_text("sub", encoding="utf-8")

    os.utime(tmp_path / "swat" / "outputs" / "run_001", (1000, 1000))
    os.utime(tmp_path / "swat" / "outputs" / "run_002", (2000, 2000))

    payload = run0_module._discover_features_export_swat_catalog(str(tmp_path))

    assert payload["latest_run_id"] == "002"
    assert [row["id"] for row in payload["runs"]] == ["002", "001"]
    assert payload["tables_by_run"]["001"] == ["hru", "rch"]
    assert payload["tables_by_run"]["002"] == ["sub"]
    assert payload["all_tables"] == ["hru", "rch", "sub"]


def test_features_export_resolve_utm_epsg_handles_int_str_and_invalid(run0_module) -> None:
    assert run0_module._resolve_features_export_utm_epsg(
        SimpleNamespace(map=SimpleNamespace(srid=32611))
    ) == 32611
    assert run0_module._resolve_features_export_utm_epsg(
        SimpleNamespace(map=SimpleNamespace(srid="32612"))
    ) == 32612
    assert run0_module._resolve_features_export_utm_epsg(
        SimpleNamespace(map=SimpleNamespace(srid="bad"))
    ) is None
    assert run0_module._resolve_features_export_utm_epsg(SimpleNamespace(map=None)) is None


def test_features_export_bootstrap_payload_includes_defaults_selectors_and_runtime(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run0_module, "current_user", _RoleUser({"Dev"}))
    monkeypatch.setattr(
        run0_module,
        "_discover_features_export_omni_selectors",
        lambda wd: ([{"id": "uniform_low", "label": "Uniform Low"}], [{"id": "c1", "label": "Contrast 1"}]),
    )
    monkeypatch.setattr(
        run0_module,
        "_discover_features_export_swat_catalog",
        lambda wd: {
            "runs": [{"id": "run_123", "label": "run_123"}],
            "latest_run_id": "run_123",
            "tables_by_run": {"run_123": ["hru", "rch"]},
            "all_tables": ["hru", "rch"],
        },
    )
    monkeypatch.setattr(
        run0_module,
        "_build_features_export_discovery_payload",
        lambda _wd, scenarios, contrasts, swat_catalog: {
            "roads_scope_available": True,
            "available_layer_ids": [
                "watershed.subcatchments",
                "omni.scenarios.hillslopes",
            ],
            "available_families": ["watershed", "omni_scenarios"],
            "refresh_channel": "features_export",
        },
    )
    monkeypatch.setattr(
        run0_module,
        "load_builtin_profiles",
        lambda: (
            {
                "key": "post_wepp",
                "label": "Post Wepp",
                "request": {
                    "format": "geopackage",
                    "units": "project",
                    "crs": "wgs",
                    "output_scopes": ["baseline"],
                    "tabular": {"concatenate_tables": False, "temporal_layout": "wide"},
                    "swat_run_id": "latest",
                    "layers": ["watershed.subcatchments"],
                },
            },
            {
                "key": "prep_details",
                "label": "Prep details",
                "request": {
                    "format": "parquet",
                    "units": "project",
                    "crs": "wgs",
                    "output_scopes": ["baseline"],
                    "tabular": {"concatenate_tables": True, "temporal_layout": "wide"},
                    "swat_run_id": "latest",
                    "layers": ["watershed.channels"],
                },
            },
        ),
    )

    payload = run0_module._build_features_export_bootstrap_payload(
        "/tmp/fake-run",
        SimpleNamespace(readonly=True),
        32611,
    )

    assert payload["defaults"] == {
        "format": "geopackage",
        "units": "project",
        "crs": "wgs",
        "output_scopes": ["baseline"],
        "tabular": {
            "concatenate_tables": False,
            "temporal_layout": "wide",
        },
    }
    assert payload["default_profile_key"] == "post_wepp"
    assert payload["profiles"]["post_wepp"]["tabular"] == {
        "concatenate_tables": False,
        "temporal_layout": "wide",
    }
    assert payload["profiles"]["post_wepp"]["swat_run_id"] == "latest"
    assert payload["profiles"]["prep_details"]["format"] == "parquet"
    assert payload["profiles"]["prep_wepp_gpkg_gdb"]["output_scopes"] == ["baseline", "roads"]
    assert payload["profiles"]["prep_wepp_gpkg_gdb"]["scenarios"] == ["uniform_low"]
    assert "omni.scenarios.hillslopes" in payload["profiles"]["prep_wepp_gpkg_gdb"]["layers"]
    assert {"key": "post_wepp", "label": "Post Wepp"} in payload["profile_buttons"]
    assert {"key": "prep_details", "label": "Prep details"} in payload["profile_buttons"]
    assert {"key": "prep_wepp_gpkg_gdb", "label": "Post Wepp (GPKG + GDB)"} in payload["profile_buttons"]
    assert payload["omni"]["scenarios"] == [{"id": "uniform_low", "label": "Uniform Low"}]
    assert payload["omni"]["contrasts"] == [{"id": "c1", "label": "Contrast 1"}]
    assert payload["swat"]["preferred_run_id"] == "run_123"
    assert payload["resolved_utm_epsg"] == 32611
    assert payload["utm_available"] is True
    assert payload["runtime"]["readonly"] is True


def test_features_export_bootstrap_virtual_profile_is_discovery_conditioned(
    run0_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run0_module, "_discover_features_export_omni_selectors", lambda wd: ([], []))
    monkeypatch.setattr(
        run0_module,
        "_discover_features_export_swat_catalog",
        lambda wd: {"runs": [], "latest_run_id": None, "tables_by_run": {}, "all_tables": []},
    )
    monkeypatch.setattr(
        run0_module,
        "_build_features_export_discovery_payload",
        lambda _wd, scenarios, contrasts, swat_catalog: {
            "roads_scope_available": False,
            "available_layer_ids": ["watershed.subcatchments"],
            "available_families": ["watershed"],
            "refresh_channel": "features_export",
        },
    )
    monkeypatch.setattr(
        run0_module,
        "load_builtin_profiles",
        lambda: (
            {
                "key": "post_wepp",
                "label": "Post Wepp",
                "request": {
                    "format": "geopackage",
                    "units": "project",
                    "crs": "wgs",
                    "output_scopes": ["baseline"],
                    "layers": ["watershed.subcatchments"],
                },
            },
        ),
    )

    payload = run0_module._build_features_export_bootstrap_payload(
        "/tmp/fake-run",
        SimpleNamespace(readonly=False),
        None,
    )

    virtual_profile = payload["profiles"]["prep_wepp_gpkg_gdb"]
    assert virtual_profile["output_scopes"] == ["baseline"]
    assert virtual_profile.get("scenarios") in (None, [])
    assert "omni.scenarios.hillslopes" not in virtual_profile["layers"]


def test_run_page_bootstrap_ttl_missing_expires_at_defaults_to_null(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["current_ttl"] = {
        "policy": "disabled",
        "user_disabled": False,
        "disabled_reason": "readonly",
    }
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert re.search(r'"expiresAt"\s*:\s*null', js) is not None


def test_run_page_bootstrap_ttl_missing_fields_defaults_cleanly(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["current_ttl"] = {}
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert re.search(r'"policy"\s*:\s*null', js) is not None
    assert re.search(r'"userDisabled"\s*:\s*false', js) is not None
    assert re.search(r'"disabledReason"\s*:\s*null', js) is not None
    assert re.search(r'"expiresAt"\s*:\s*null', js) is not None


def test_run_page_bootstrap_public_readonly_ttl_missing_expires_at(run0_template_app) -> None:
    context = _bootstrap_context(set())
    context["ron"].readonly = True
    context["user"] = SimpleNamespace(is_authenticated=False)
    context["current_ttl"] = {
        "policy": "disabled",
        "user_disabled": False,
        "disabled_reason": "readonly",
    }

    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)

    assert re.search(r'"readonly"\s*:\s*true', js) is not None
    assert re.search(r'"isAuthenticated"\s*:\s*false', js) is not None
    assert re.search(r'"expiresAt"\s*:\s*null', js) is not None


@pytest.mark.parametrize("enabled", [False, True])
def test_single_input_policy_overrides_load_all_bootstrap(run0_template_app, enabled):
    import json
    from wepppy.nodb.single_input_policy import EXCLUDED_FEATURES
    context = _bootstrap_context({"Root"})
    context["ash"].has_ash_results = False
    context["show_rusle"] = True
    context["ron"].single_user_defined_uploads = enabled
    context["ron"].mods = list(EXCLUDED_FEATURES)
    context["playwright_load_all"] = True
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    policy = js[js.index("function applySingleInputPolicy("):js.index("    window.site_prefix")]
    # Execute the rendered policy after the same load-all flag expansion.
    script = policy[:policy.index("    applySingleInputPolicy(modsFlags, runContext);")]
    script += "\nconst flags = Object.fromEntries(" + json.dumps(sorted(EXCLUDED_FEATURES)) + ".map(x => [x, true]));"
    script += "\nconst context = {flags: {singleUserDefinedUploads: " + json.dumps(enabled) + ", initialHasSbs: true}};"
    script += "\napplySingleInputPolicy(flags, context);"
    script += "\nif (Object.values(flags).some(x => x !== " + json.dumps(not enabled) + ")) process.exit(1);"
    subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)
    assert js.index("applySingleInputPolicy(modFlags, context);") > js.index("modFlags.baer = true;")


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("preview", [False, True])
@pytest.mark.parametrize("state", ["absent", "initialized", "empty_results", "results"])
def test_observed_visibility_uses_enabled_state_or_retained_results(
    run0_module, enabled, preview, state,
):
    observed = {
        "absent": None,
        "initialized": SimpleNamespace(results=None),
        "empty_results": SimpleNamespace(results={}),
        "results": SimpleNamespace(results={"Streamflow (mm)": {"NSE": 0.8}}),
    }[state]
    assert run0_module._observed_visible(
        ["observed"] if enabled else ["disturbed", "roads"], observed,
        playwright_load_all=preview,
    ) is (enabled or preview or state in {"empty_results", "results"})


@pytest.mark.parametrize("state", [None, SimpleNamespace(results=None), SimpleNamespace(results={})])
def test_observed_bootstrap_results_require_present_state(run0_template_app, state):
    context = _bootstrap_context(set())
    context["ron"].mods = []
    context["observed"] = state
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    expected = "true" if state is not None and state.results is not None else "false"
    assert re.search(r'"observed"\s*:\s*\{\s*"hasResults"\s*:\s*' + expected, js)
    assert _extract_mod_flag(js, "observed") == expected


@pytest.mark.parametrize("visible", [False, True])
def test_observed_bootstrap_only_constructs_visible_controller(run0_template_app, visible):
    context = _bootstrap_context(set())
    context["show_observed"] = visible
    with run0_template_app.app_context():
        js = render_template("run_page_bootstrap.js.j2", **context)
    start = js.index("function createBootstrapEntries(")
    # Execute the actual controller selection with unrelated controller symbols absent.
    end = js.index("\n    }", start) + len("\n    }")
    script = "const Observed = {getInstance: () => ({})}; function applySingleInputPolicy() {}\n"
    script += "const document = {getElementById: () => null};\n" + js[start:end]
    script += "\nconst entries = createBootstrapEntries({mods: {flags: {observed: " + str(visible).lower() + "}}, flags: {}, ui: {}});"
    script += "\nif (entries.filter(x => x.name === 'observed').length !== " + str(int(visible)) + ") process.exit(1);"
    subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)
