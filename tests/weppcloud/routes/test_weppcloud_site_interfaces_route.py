from __future__ import annotations

from pathlib import Path

import pytest
from bs4 import BeautifulSoup

pytest.importorskip("flask")
from flask import Flask, url_for

import wepppy.weppcloud.routes.weppcloud_site as site_module
from wepppy.weppcloud._jinja_filters import usersum_doc_link
from wepppy.weppcloud.feature_registry.schema import ConfigSpec
from wepppy.weppcloud.routes.usersum import usersum_bp
from wepppy.weppcloud.routes.utilities import utilities_bp
from wepppy.weppcloud.utils.helpers import url_for_run

pytestmark = [pytest.mark.routes, pytest.mark.unit]


class _User:
    def __init__(self, roles: set[str] | None = None) -> None:
        self._roles = set(roles or set())
        self.is_authenticated = True

    def has_role(self, role: str) -> bool:
        return role in self._roles


@pytest.fixture()
def interfaces_client(monkeypatch: pytest.MonkeyPatch):
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(site_module.weppcloud_site_bp)

    current_user = _User(set())
    monkeypatch.setattr(site_module, "current_user", current_user)

    entries = (
        ConfigSpec(
            id="user-config",
            label="User Config",
            cfg_path="wepppy/nodb/configs/disturbed9002.cfg",
            maturity="stable",
            internal_reason=None,
            embargo_until=None,
            min_role="user",
            requires_backend="any",
            replaced_by=None,
        ),
        ConfigSpec(
            id="power-config",
            label="Power Config",
            cfg_path="wepppy/nodb/configs/disturbed9002.cfg",
            maturity="preview",
            internal_reason=None,
            embargo_until=None,
            min_role="poweruser",
            requires_backend="any",
            replaced_by=None,
        ),
        ConfigSpec(
            id="admin-config",
            label="Admin Config",
            cfg_path="wepppy/nodb/configs/disturbed9002.cfg",
            maturity="internal",
            internal_reason="beta",
            embargo_until=None,
            min_role="dev",
            requires_backend="any",
            replaced_by=None,
        ),
    )
    monkeypatch.setattr(site_module, "load_config_registry", lambda: entries)
    monkeypatch.setattr(site_module, "config_registry_by_id", lambda: {entry.id: entry for entry in entries})
    monkeypatch.setattr(
        site_module,
        "url_for",
        lambda endpoint, **values: "/usersum/view/weppcloud/user-guide.md",
    )

    captured: dict[str, object] = {}

    def _fake_render(template_name: str, **context):
        captured["template_name"] = template_name
        captured["context"] = context
        return "ok"

    monkeypatch.setattr(site_module, "render_template", _fake_render)

    with app.test_client() as client:
        yield client, captured, current_user


def test_interfaces_route_filters_visible_configs_for_regular_user(interfaces_client) -> None:
    client, captured, current_user = interfaces_client
    current_user._roles.clear()

    response = client.get("/interfaces/")

    assert response.status_code == 200
    assert captured["template_name"] == "interfaces.htm"
    visible_config_ids = captured["context"]["visible_config_ids"]
    assert visible_config_ids == {"user-config"}
    assert captured["context"]["config_maturity_labels"] == {
        "user-config": "Stable",
        "power-config": "Preview",
        "admin-config": "Internal",
    }
    assert captured["context"]["maturity_definition_href"].endswith("#feature-maturity-labels")


def test_interfaces_route_filters_visible_configs_for_root_user(interfaces_client) -> None:
    client, captured, current_user = interfaces_client
    current_user._roles = {"Root"}

    response = client.get("/interfaces/")

    assert response.status_code == 200
    assert captured["template_name"] == "interfaces.htm"
    visible_config_ids = captured["context"]["visible_config_ids"]
    assert visible_config_ids == {"user-config", "power-config", "admin-config"}
    assert captured["context"]["maturity_definition_href"].endswith("#feature-maturity-labels")


@pytest.mark.parametrize("authenticated,allow,expected", [(False, False, False), (False, True, True), (True, False, True), (True, True, True)])
def test_interfaces_creation_availability(interfaces_client, authenticated, allow, expected):
    client, captured, user = interfaces_client
    user.is_authenticated = authenticated
    client.application.config["WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION"] = allow
    assert client.get("/interfaces/").status_code == 200
    assert captured["context"]["can_create_project"] is expected


@pytest.mark.parametrize("authenticated,roles,member,acknowledged", [
    (True, set(), True, True), (True, set(), True, False), (True, {"Dev"}, False, True),
    (True, set(), False, False), (False, set(), False, False),
], ids=["member", "missing-acknowledgment", "ungranted-dev", "signed-in", "anonymous"])
def test_public_palouse_card_gates_project_creation(monkeypatch, authenticated, roles, member, acknowledged):
    web_root = Path(site_module.__file__).resolve().parents[1]
    app = Flask(__name__, template_folder=web_root / "templates", static_folder=web_root / "static")
    app.config["TESTING"] = True
    app.register_blueprint(site_module.weppcloud_site_bp)
    app.config["SITE_PREFIX"] = "/weppcloud"
    app.config["USERSUM_SEARCH_DISABLE_POSTGRES"] = "true"
    for endpoint in ("user.runs", "user.profile", "security.login", "security.logout", "admin.runid_query"):
        app.add_url_rule(f"/{endpoint}", endpoint)
    app.register_blueprint(usersum_bp)
    app.register_blueprint(utilities_bp)

    from wepppy.weppcloud.utils import feature_access_flask as access
    from wepppy.weppcloud.utils.feature_access import VerifiedPrincipal

    principal = VerifiedPrincipal("human", 1, frozenset(roles)) if authenticated else VerifiedPrincipal()
    monkeypatch.setattr(access, "current_principal", lambda: principal)
    monkeypatch.setattr(access._FlaskStore, "membership",
                        lambda self, user_id, group, **kw: (member and group == "palouse-agriculture", acknowledged))
    user = _User(roles)
    user.is_authenticated = authenticated
    monkeypatch.setattr(site_module, "current_user", user)
    app.jinja_env.globals.update(
        current_user=user,
        static_url=lambda path: url_for("static", filename=path),
        usersum_doc_link=usersum_doc_link,
        url_for_run=url_for_run,
    )

    client = app.test_client()
    response = client.get("/interfaces/")
    assert response.status_code == 200
    page = BeautifulSoup(response.text, "html.parser")
    [card] = [article for article in page.select("article") if "Palouse Agriculture" in article.get_text()]
    assert card is page.select('section[aria-labelledby="section-site-resources"] article')[-1]
    assert card.h3.get_text(strip=True) == "WEPP-Forest-WQ for Palouse Agriculture"
    assert card.select_one(".wc-maturity-pill").get_text(strip=True) == "Internal"
    guide = card.find("a", string="Palouse Agriculture guide to rotations, tillage, and nitrogen rates")
    assert guide["href"] == "/weppcloud/usersum/doc/usersum.source.palouse_agriculture"
    # The reverse proxy strips the deployment prefix before forwarding to Flask.
    response = client.get(guide["href"].removeprefix("/weppcloud"))
    assert response.status_code == 200
    document = BeautifulSoup(response.data, "html.parser")
    assert document.find("h2", string="Run the Reference N and Reduced N scenarios")
    assert document.select_one('a.wc-usersum-nav-link[aria-current="page"]')["href"] == guide["href"]
    index = client.get("/usersum/")
    assert index.status_code == 200
    assert guide["href"] in index.get_data(as_text=True)
    search = client.get("/usersum/api/search", query_string={"q": "Palouse Agriculture", "role": "user"})
    assert search.status_code == 200
    assert "usersum.source.palouse_agriculture" in {doc["doc_id"] for doc in search.json["results"]}
    image_url = card.select_one(".wc-feature__media img")["src"]
    assert image_url == "/static/images/interfaces/palouse-interface.jpg"
    image = client.get(image_url)
    assert image.status_code == 200
    assert image.mimetype == "image/jpeg"
    notice = card.select_one("p em")
    if not (member and acknowledged):
        assert not card.select("form, button")
        assert notice.get_text(" ", strip=True) == (
            "Only internal beta users can create Palouse Agriculture projects. "
            "Contact WEPPcloud administrators to join the beta."
        )
        contact_path, fragment = notice.a["href"].split("#")
        contact = client.get(contact_path.removeprefix("/weppcloud"), follow_redirects=True)
        assert contact.status_code == 200
        assert BeautifulSoup(contact.data, "html.parser").find(id=fragment)
        return
    assert notice is None
    forms = card.select('form[method="post"][action="/rq-engine/create/"]')
    actions = {}
    for form in forms:
        preset = form.select_one('input[name="config"]')["value"]
        assert form.select_one('input[name="unitizer:is_english"][data-unitizer-input]')
        button = form.select_one('button[data-run-menu][data-run-action="/rq-engine/create/"]')
        actions[preset] = button.get_text(strip=True)
    assert actions == {
        "palouse-agriculture": "Start Palouse Agriculture run",
        "palouse-agriculture-mofe": "Start Palouse Agriculture Multiple OFE run",
    }
