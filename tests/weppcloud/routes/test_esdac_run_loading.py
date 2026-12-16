"""Exercise the persisted soil reader and the actual run-page soil include."""
from __future__ import annotations

import json
import re
from types import SimpleNamespace

import pytest
from jinja2 import ChoiceLoader, DictLoader

import wepppy.nodb.base as base
from tests.nodb.test_base_boundary_characterization import _RedisStub
from tests.weppcloud.routes.test_pure_controls_render import jinja_env  # noqa: F401
from wepppy.eu.soils.esdac.subsoil import DEFAULT_SUBSOIL, InvalidSubsoilProfile, validate_subsoil_profile
from wepppy.nodb.core.soils import Soils, SoilsMode

pytestmark = pytest.mark.routes
CUSTOM = dict(DEFAULT_SUBSOIL, clay=28.0, sand=37.0, bulk_density=1.55)
LEGACY = {"_old_" + k if k in ("clay", "sand") else k: v for k, v in CUSTOM.items()}


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(base, "redis_lock_client", _RedisStub())
    monkeypatch.setattr(base, "redis_nodb_cache_client", None)
    try:
        yield Soils(str(tmp_path), "eu-disturbed.cfg")
    finally:
        Soils.cleanup_run_instances(str(tmp_path))


def render_page(jinja_env, soils, readonly=False):
    from tests.weppcloud.routes.pure_controls.environment import RUN_0_TEMPLATE_ROOT
    from wepppy.weppcloud.routes.run_0.run_0_bp import _soil_editor_context

    # Keep real run navigation, soil fields and macros. Omit unrelated panels.
    source = (RUN_0_TEMPLATE_ROOT / "runs0_pure.htm").read_text()
    unrelated = {
        name: "" for name in re.findall(r"{% include ['\"]([^'\"]+)", source)
        if name != "controls/soil_pure.htm"
    }
    unrelated["base_pure.htm"] = "{% block body_container %}{% endblock %}"
    env = jinja_env.overlay(loader=ChoiceLoader([DictLoader(unrelated), jinja_env.loader]))
    return env.get_template("runs0_pure.htm").render(
        ron=SimpleNamespace(mods=[], enable_landuse_change=False, readonly=readonly),
        soils=soils, **_soil_editor_context(soils), soildboptions=[], disturbed=None, playwright_load_all=False,
        toc_task_emojis={}, roads=None, debris_flow=None,
    )


def test_saved_custom_profile_survives_cold_reload(project, jinja_env):
    project.esdac_subsoil_defaults = CUSTOM
    loaded = Soils.load_detached(project.wd)
    assert loaded.esdac_subsoil_defaults == CUSTOM
    html = render_page(jinja_env, loaded)
    assert 'id="climate"' in html
    for key, value in CUSTOM.items():
        assert re.search(rf'name="esdac_subsoil_{key}"[^>]*value="{value}"', html)


@pytest.mark.parametrize("cache", [False, True])
def test_legacy_saved_profile_recovered_only_on_load(project, monkeypatch, tmp_path, cache, jinja_env):
    if cache:
        monkeypatch.setattr(base, "redis_nodb_cache_client", _RedisStub())
    with project.locked():
        project._esdac_subsoil_defaults = LEGACY.copy()
    path = tmp_path / "soils.nodb"
    before = path.read_bytes()
    Soils.cleanup_run_instances(project.wd)
    if cache:
        def unexpected(*args, **kwargs):
            pytest.fail("Expected a cache hit")
        monkeypatch.setattr(base._read_retry, "read_text_snapshot", unexpected)
    loaded = Soils.getInstance(project.wd)
    assert loaded.esdac_subsoil_defaults == CUSTOM
    assert 'value="28.0"' in render_page(jinja_env, loaded)
    assert path.read_bytes() == before
    with pytest.raises(InvalidSubsoilProfile):
        validate_subsoil_profile(LEGACY)
    loaded.initial_sat = 0.65
    assert json.loads(path.read_bytes())["py/state"]["_esdac_subsoil_defaults"] == CUSTOM


@pytest.mark.parametrize("saved", [
    {"clay": 25}, dict(LEGACY, clay=28), dict(CUSTOM, sand="<script>bad()</script>"),
    dict(CUSTOM, bulk_density=-1), "broken",
])
def test_invalid_profile_does_not_block_run_page(project, jinja_env, tmp_path, saved):
    with project.locked():
        project._esdac_subsoil_defaults = saved
    path = tmp_path / "soils.nodb"
    before = path.read_bytes()
    soils = Soils.load_detached(project.wd)
    html = render_page(jinja_env, soils)
    assert 'id="climate"' in html and 'id="btn_build_soil"' in html
    assert 'Enter all six values' in html and 'bad()' not in html
    assert re.search(r'<details[^>]*open[^>]*>\s*<summary[^>]*>\s*<span[^>]*>Advanced options', html)
    fields = re.findall(r'<input[^>]*name="esdac_subsoil_[^>]*>', html)
    assert len(fields) == 6 and all('value=""' in tag for tag in fields)
    assert path.read_bytes() == before
    with pytest.raises(InvalidSubsoilProfile):
        _ = soils.esdac_subsoil_defaults


@pytest.mark.parametrize("saved", [pytest.param(..., id="absent"), None, {}])
def test_empty_profile_renders_existing_preset(project, jinja_env, saved):
    if saved is not ...:
        project._esdac_subsoil_defaults = saved
    html = render_page(jinja_env, project)
    for key, value in DEFAULT_SUBSOIL.items():
        assert re.search(rf'name="esdac_subsoil_{key}"[^>]*value="{value}"', html)
    assert "incomplete or invalid" not in html


def test_invalid_profile_respects_readonly_and_mode(project, jinja_env):
    project._esdac_subsoil_defaults = {"sand": 30}
    html = render_page(jinja_env, project, readonly=True)
    assert "Ask the project owner" in html
    assert 'data-readonly="true"' in html
    assert len(re.findall(r'<input[^>]*name="esdac_subsoil_[^>]*disabled', html)) == 6
    project._mode = SoilsMode.SingleDb
    html = render_page(jinja_env, project)
    assert re.search(r'<fieldset id="soil_esdac_subsoil_defaults"[^>]*hidden', html)
    assert len(re.findall(r'<input[^>]*name="esdac_subsoil_[^>]*disabled', html)) == 6
    project._soils_map = "custom.tif"
    assert "esdac_subsoil_" not in render_page(jinja_env, project)


def test_legacy_migration_only_renames_object_attributes():
    encoded = json.dumps({
        "py/object": "wepppy.nodb.core.soils.Soils",
        "clay_pct": 9,
        "soils": {"sand": {
            "py/object": "wepppy.soils.ssurgo.ssurgo.SoilSummary",
            "clay": 18, "sand": 30, "texture": "clay", "desc": "sand",
        }},
        "metadata": {"clay": "sand", "texture": "ll"},
        "_esdac_subsoil_defaults": CUSTOM,
    })
    soils = Soils._decode_jsonpickle(Soils._preprocess_json_for_decode(encoded))
    assert soils._old_clay_pct == 9
    summary = soils.soils["sand"]
    assert (summary._old_clay, summary._old_sand, summary._texture, summary.desc) == (18, 30, "clay", "sand")
    assert soils.metadata == {"clay": "sand", "texture": "ll"}
    assert soils.esdac_subsoil_defaults == CUSTOM
