from __future__ import annotations

import re
from types import SimpleNamespace

import pytest
from bs4 import BeautifulSoup
from jinja2 import Environment

from wepppy.weppcloud.feature_registry.runtime import (
    config_maturity_badge,
    load_config_registry,
)

from .environment import _template_user


def _login_url(endpoint: str, **values) -> str:
    if endpoint == "security.login":
        return f"/login?next={values.get('next', '')}"
    if endpoint == "weppcloud_site.interfaces":
        return "/interfaces/"
    return f"/mock/{endpoint}"


def _interface_url(endpoint: str, **values) -> str:
    if endpoint == "static":
        return f"/static/{values['filename']}"
    return f"/mock/{endpoint}"


def _registry_context() -> dict:
    entries = load_config_registry()
    return {
        "config_registry_map": {entry.id: SimpleNamespace(id=entry.id) for entry in entries},
        "config_maturity_labels": {entry.id: config_maturity_badge(entry) for entry in entries},
    }


def test_interfaces_template_shows_login_bypass_banner_for_anonymous_user(jinja_env: Environment) -> None:
    template = jinja_env.get_template("interfaces.htm")
    anon_user = _template_user(authenticated=False)

    rendered = template.render(
        user=anon_user,
        current_user=anon_user,
        url_for=_login_url,
        cap_base_url="/cap",
        cap_asset_base_url="/cap/assets",
        cap_site_key="test-site-key",
        rq_engine_token="token",
    )

    assert ">Login</a> to Bypass Captchas" in rendered
    assert 'href="/login?next=/interfaces/"' in rendered
    assert 'name="rq_token"' not in rendered


def test_interfaces_template_renders_exact_anonymous_cap_creation_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.overlay(autoescape=True).get_template("interfaces.htm")
    anon_user = _template_user(authenticated=False)

    rendered = template.render(
        user=anon_user,
        current_user=anon_user,
        url_for=lambda endpoint, **values: (
            f"/static/{values.get('filename', '')}"
            if endpoint == "static"
            else f"/mock/{endpoint}"
        ),
        static_url=lambda path: f"/static/{path}",
        cap_base_url="/cap",
        cap_asset_base_url="/cap/assets",
        cap_site_key='site-key"><script>alert(1)</script>',
        visible_config_ids={"disturbed9002"},
        config_registry_map={"disturbed9002": SimpleNamespace(id="disturbed9002")},
        config_maturity_labels={"disturbed9002": "Stable"},
        maturity_definition_href="/guide#maturity",
    )

    assert rendered.count('name="config" value="disturbed9002"') == 1
    assert 'method="post" action="/rq-engine/create/"' in rendered
    assert 'data-cap-section="disturbed" data-cap-required="true"' in rendered
    assert 'name="cap_token" value="" data-cap-token' in rendered
    assert 'name="unitizer:is_english" value="" data-unitizer-input' in rendered
    assert 'type="button"' in rendered
    assert 'data-run-action="/rq-engine/create/"' in rendered
    assert "creation_idempotency_key" in rendered
    assert 'aria-disabled="true" disabled' in rendered
    assert '/cap/assets/widget.js' in rendered
    assert '/cap/assets/floating.js' in rendered
    assert 'window.CAP_CUSTOM_WASM_URL = "/cap/assets/cap_wasm.js";' in rendered
    assert '<script>alert(1)</script>' not in rendered


@pytest.mark.parametrize(
    ("template_name", "section", "configs"),
    [
        (
            "locations/portland/index.htm",
            "locations-portland",
            [
                "portland-wepp_bd16b69_snow",
                "portland-simfire-eagle-snow",
                "portland-simfire-norse-snow",
            ],
        ),
        (
            "locations/seattle/index.htm",
            "locations-seattle",
            [
                "seattle-snow",
                "seattle-simfire-eagle-snow",
                "seattle-simfire-norse-snow",
            ],
        ),
        (
            "locations/spu/index.htm",
            "locations-spu",
            [
                "seattle-snow",
                "seattle-simfire-eagle-snow",
                "seattle-simfire-norse-snow",
            ],
        ),
    ],
)
def test_regional_templates_render_exact_anonymous_creation_contract(
    jinja_env: Environment,
    template_name: str,
    section: str,
    configs: list[str],
) -> None:
    from wepppy.weppcloud.utils.portland_collections import collections

    anon_user = SimpleNamespace(
        has_role=lambda role: False,
        roles=[],
        is_authenticated=False,
    )
    rendered = jinja_env.overlay(autoescape=True).get_template(template_name).render(
        current_user=anon_user,
        user=anon_user,
        url_for=lambda endpoint, **values: f"/mock/{endpoint}/{values.get('file', '')}",
        static_url=lambda path: f"/static/{path}",
        cap_base_url="/cap",
        cap_asset_base_url="/cap/assets",
        cap_site_key="regional-site-key",
        rq_engine_token=None,
        url_for_run=lambda endpoint, runid, config, skip_migration_check: (
            f"/weppcloud/runs/{runid}/{config}/?skip_migration_check={skip_migration_check}"
        ),
        portland_collections=collections(),
    )

    creation_forms = re.findall(
        r'<form\b[^>]*\baction="/rq-engine/create/"[^>]*>',
        rendered,
        re.DOTALL,
    )
    assert len(creation_forms) == len(configs)
    assert rendered.count(f'data-cap-section="{section}" data-cap-required="true"') == len(
        configs
    )
    assert rendered.count('name="cap_token" value="" data-cap-token') == len(configs)
    assert rendered.count('aria-disabled="true" disabled') >= len(configs)
    for config in configs:
        assert f'name="config" value="{config}"' in rendered
    assert '/cap/assets/widget.js' in rendered
    assert '/cap/assets/floating.js' in rendered


def test_joh_location_template_remains_presentation_only(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("locations/joh/index.htm").render(
        current_user=SimpleNamespace(is_authenticated=False),
        url_for=lambda endpoint, **values: f"/mock/{endpoint}/{values.get('file', '')}",
        static_url=lambda path: f"/static/{path}",
    )

    assert "<form" not in rendered
    assert 'action="/rq-engine/create/"' not in rendered
    assert "cap-widget" not in rendered


def test_authenticated_create_index_offers_one_default_action_per_config(
    jinja_env: Environment,
) -> None:
    auth_user = SimpleNamespace(
        has_role=lambda role: False,
        roles=[],
        is_authenticated=True,
        is_anonymous=False,
    )
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "run_0/create_index.htm"
    ).render(
        current_user=auth_user,
        user=auth_user,
        configs=["disturbed9002", "earth"],
        url_for=lambda endpoint, **kwargs: f"/mock/{endpoint}",
        rq_engine_token="<rq-token>",
        static_url=lambda path: f"/static/{path}",
    )

    assert 'href="/mock/weppcloud_site.config_builder">Config Builder</a>' in rendered
    assert "advanced users only" in rendered
    assert "obsolete" in rendered
    assert rendered.count('method="post" action="/rq-engine/create/"') == 2
    for config in ("disturbed9002", "earth"):
        assert rendered.count(f'name="config" value="{config}"') == 1
    assert 'name="general:dem_db"' not in rendered
    assert 'name="watershed:delineation_backend"' not in rendered
    assert rendered.count('name="rq_token" value="&lt;rq-token&gt;"') == 2
    assert 'name="cap_token"' not in rendered
    assert "cap-widget" not in rendered


def test_cap_gate_renders_escaped_continuation_reason_and_runtime_config(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.overlay(autoescape=True).get_template("cap_gate.htm").render(
        current_user=SimpleNamespace(is_authenticated=False),
        user=SimpleNamespace(is_authenticated=False),
        cap_reason='<img src=x onerror="alert(1)">',
        cap_next="/interfaces/?next=<unsafe>",
        cap_verify_url="/cap/verify",
        cap_api_endpoint="/cap/",
        cap_asset_base_url="/cap/assets",
        url_for=lambda endpoint, **values: f"/login?next={values.get('next', '')}",
        static_url=lambda path: f"/static/{path}",
        csrf_token=lambda: "csrf-1",
    )

    assert "&lt;img src=x onerror=&#34;alert(1)&#34;&gt;" in rendered
    assert '<img src=x onerror="alert(1)">' not in rendered
    assert 'var nextUrl = "/interfaces/?next=\\u003cunsafe\\u003e";' in rendered
    assert 'var verifyUrl = "/cap/verify";' in rendered
    assert 'var apiEndpoint = "/cap/";' in rendered
    assert 'window.CAP_CUSTOM_WASM_URL = "/cap/assets/cap_wasm.js";' in rendered
    assert 'src="/cap/assets/widget.js"' in rendered


def test_interfaces_template_hides_login_bypass_banner_for_authenticated_user(jinja_env: Environment) -> None:
    template = jinja_env.get_template("interfaces.htm")
    auth_user = _template_user(authenticated=True)

    rendered = template.render(
        user=auth_user,
        current_user=auth_user,
        url_for=_login_url,
        rq_engine_token="token",
    )

    assert "Login to Bypass Captchas" not in rendered
    assert 'href="/login?next=/interfaces/"' not in rendered
    assert 'name="rq_token"' not in rendered


@pytest.mark.parametrize("is_authenticated", [False, True])
def test_interfaces_template_links_diagnostics_from_more_menu_for_all_users(
    jinja_env: Environment,
    is_authenticated: bool,
) -> None:
    template = jinja_env.get_template("interfaces.htm")
    current_user = _template_user(authenticated=is_authenticated)

    def _url_for(endpoint: str, **values) -> str:
        if endpoint == "weppcloud_site.diagnostics":
            return "/diagnostics/"
        return f"/mock/{endpoint}"

    rendered = template.render(
        user=current_user,
        current_user=current_user,
        url_for=_url_for,
        rq_engine_token="token",
    )

    assert '<summary class="wc-nav__menu-button">More</summary>' in rendered
    assert 'href="/diagnostics/"' in rendered
    assert re.search(r'href="/diagnostics/">\s*Diagnostics\s*</a>', rendered)
    if not is_authenticated:
        assert 'href="/mock/security.login">Login</a>' in rendered


@pytest.mark.parametrize("authenticated,roles", [
    (False, set()), (True, set()), (True, {"PowerUser"}), (True, {"Dev"}),
    (True, {"Root"}), (True, {"Admin"}), (True, {"Admin", "Dev"}), (True, {"Admin", "Root"}),
])
def test_interfaces_menu_role_matrix(jinja_env, authenticated, roles):
    user = SimpleNamespace(has_role=roles.__contains__, is_authenticated=authenticated)
    rendered = jinja_env.get_template("interfaces.htm").render(
        user=user, current_user=user, url_for=lambda endpoint, **kwargs: f"/weppcloud/{endpoint}",
    )
    menus = BeautifulSoup(rendered, "html.parser").select("nav.wc-interfaces-nav > details")
    assert [menu.summary.text for menu in menus] == (["Utilities", "More", "Admin"] if "Admin" in roles else ["Utilities", "More"])
    utilities, *menus = menus
    assert [a.text for a in utilities.select("a")] == [
        "QR Code Generator", "JWT Decoder", "Shapefile Converter", "MD to HTML",
        "Variable Channel Critical Shear Calculator",
    ]
    more = ["Diagnostics"]
    if roles:
        more.append("Config Builder")
    if "Admin" in roles:
        more.append("Create Batch Run")
    if authenticated:
        more.append("Logout")
    assert [a.get_text(strip=True) for a in menus[0].select("a")] == more
    if "Admin" in roles:
        entries = [("RQ Info", "rq_info_details.rq_info_details"), ("Runid Query", "admin.runid_query"),
                   ("Feature Access", "admin.feature_access")]
        group = menus[1].select_one('[role="group"]')
        if "Root" in roles:
            entries.extend([("Run Sync", "run_sync_dashboard.run_sync_dashboard"), ("Usermod", "admin.usermod")])
            assert group.find(id=group["aria-labelledby"]).text == "Admin + Root"
            assert [link.text for link in group.select("a")] == ["Run Sync", "Usermod"]
        else:
            assert group is None
        assert [(a.text, a["href"]) for a in menus[1].select("a")] == [
            (label, f"/weppcloud/{endpoint}") for label, endpoint in entries
        ]


def test_interfaces_template_renders_earth_launch_card(jinja_env: Environment) -> None:
    template = jinja_env.get_template("interfaces.htm")
    auth_user = _template_user(authenticated=True)

    rendered = template.render(
        user=auth_user,
        current_user=auth_user,
        url_for=_interface_url,
        rq_engine_token="token",
    )

    assert "WEPPcloud-(Un)Disturbed-Earth" in rendered
    assert "images/interfaces/earth-interface.png" in rendered
    assert 'name="config" value="earth"' in rendered
    assert "Earth interface guidance" in rendered
    assert "WEPPcloud-WBT" in rendered
    assert rendered.index("WEPPcloud-AU") < rendered.index("WEPPcloud-(Un)Disturbed-Earth") < rendered.index("WEPPcloud-RHEM")


def test_interfaces_template_renders_registry_maturity_badges(jinja_env: Environment) -> None:
    template = jinja_env.get_template("interfaces.htm")
    auth_user = _template_user(authenticated=True)

    rendered = template.render(
        user=auth_user,
        current_user=auth_user,
        url_for=_interface_url,
        rq_engine_token="token",
        **_registry_context(),
    )

    assert rendered.count('aria-label="Interface maturity:') == 11
    assert rendered.count('href="/mock/usersum.view_markdown#feature-maturity-labels"') == 11
    page = BeautifulSoup(rendered, "html.parser")
    badge = page.select_one('article[aria-labelledby="section-palouse-agriculture"] .wc-maturity-pill')
    assert badge.get_text(strip=True) == "Internal"
    assert 'name="config" value="disturbed9002_wbt"' in rendered

    disturbed_section = re.search(
        r'<section class="wc-panel" aria-labelledby="section-disturbed">(.|\n)*?</section>',
        rendered,
    )
    assert disturbed_section is not None
    assert disturbed_section.group(0).count('aria-label="Interface maturity:') == 1

    reveg_section = re.search(
        r'<section class="wc-panel" aria-labelledby="section-revegetation">(.|\n)*?</section>',
        rendered,
    )
    assert reveg_section is not None
    assert reveg_section.group(0).count('aria-label="Interface maturity:') == 1

    legacy_section = re.search(
        r'<section class="wc-panel wc-stack" aria-labelledby="section-legacy">(.|\n)*?</section>',
        rendered,
    )
    assert legacy_section is not None
    assert legacy_section.group(0).count('aria-label="Interface maturity:') == 2


@pytest.mark.parametrize("visibility", [{}, {"visible_config_ids": set()}], ids=["absent", "empty"])
def test_interfaces_template_omits_palouse_without_visibility(jinja_env, visibility):
    """Omit both Palouse launch actions while keeping the public card discoverable."""
    user = _template_user(authenticated=True)
    rendered = jinja_env.get_template("interfaces.htm").render(
        current_user=user,
        user=user,
        can_create_project=True,
        url_for=_interface_url,
        **visibility,
    )
    page = BeautifulSoup(rendered, "html.parser")
    card = page.select_one('article[aria-labelledby="section-palouse-agriculture"]')
    assert "Palouse Agriculture" in card.h3.get_text()
    assert card.img["src"] == "/static/images/interfaces/palouse-interface.jpg"
    assert "Only internal beta users" in card.select_one("em").get_text()
    assert not card.select("form, button")
    assert not page.select('input[name="config"][value^="palouse-agriculture"]')


def test_interfaces_template_applies_visible_config_filter(jinja_env: Environment) -> None:
    template = jinja_env.get_template("interfaces.htm")
    auth_user = _template_user(authenticated=True)

    rendered = template.render(
        user=auth_user,
        current_user=auth_user,
        url_for=_interface_url,
        rq_engine_token="token",
        **_registry_context(),
        visible_config_ids={"disturbed9002_wbt"},
    )

    assert 'name="config" value="disturbed9002_wbt"' in rendered
    assert 'name="config" value="disturbed9002"' not in rendered
    assert 'name="config" value="reveg"' not in rendered


@pytest.mark.parametrize("authenticated,allow", [(False, False), (False, True), (True, False), (True, True)])
def test_interfaces_creation_policy_renders_all_launch_surfaces(jinja_env, authenticated, allow):
    user = SimpleNamespace(has_role=lambda role: True, roles=[], is_authenticated=authenticated)
    rendered = jinja_env.get_template("interfaces.htm").render(
        current_user=user, user=user, can_create_project=authenticated or allow,
        url_for=_interface_url,
        static_url=lambda path: f"/static/{path}",
        cap_base_url="/cap", cap_asset_base_url="/cap/assets", cap_site_key="test-key",
    )
    card = rendered.split('<article class="wc-feature" aria-labelledby="section-i-crews">', 1)[1].split("</article>", 1)[0]
    assert "OIA-2242769" in card
    assert "i-crews-interface.png" in card
    if authenticated or allow:
        assert rendered.count('class="wc-run-form"') == 17
        for preset in ("i-crews", "i-crews-mofe"):
            assert f'name="config" value="{preset}"' in card
        assert card.count('<form class="wc-run-form" method="post" action="/rq-engine/create/"') == 2
        assert ('data-cap-required="true"' in card) is (not authenticated)
        assert 'id="run-context-menu"' in rendered
    else:
        assert 'class="wc-run-form"' not in rendered
        assert 'data-run-action=' not in rendered
        assert 'id="run-context-menu"' not in rendered
        assert '>Sign in</a> to create a project.' in rendered
        assert 'WEPPcloud-Disturbed' in rendered
    if not authenticated and allow:
        assert '<cap-widget' in rendered
        assert '/cap/assets/widget.js' in rendered
    else:
        assert '<cap-widget' not in rendered
        assert '/cap/assets/widget.js' not in rendered
        assert '/cap/assets/floating.js' not in rendered
