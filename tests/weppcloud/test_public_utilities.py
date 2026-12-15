"""HTTP contracts for the standalone Markdown renderer and public bookmarks."""

import pytest
from flask import Flask
from flask_wtf.csrf import CSRFProtect, generate_csrf

from wepppy.markdown_render import render_markdown
from wepppy.weppcloud.routes.utilities import MAX_BYTES, TOOLS, bound_markdown_request, utilities_bp


@pytest.fixture
def client():
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="synthetic-utilities-test")
    app.before_request(bound_markdown_request)
    CSRFProtect(app)
    app.register_blueprint(utilities_bp)
    app.add_url_rule("/test-token", view_func=generate_csrf)
    return app.test_client()


def post(client, **kwargs):
    token = client.get("/test-token").text
    return client.post("/utilities/md-to-html/convert", headers={"X-CSRFToken": token}, **kwargs)


def test_public_bookmarks(client):
    urls = client.application.url_map.bind("example.invalid")
    for tool in TOOLS:
        path = urls.build("utilities.page", {"tool": tool})
        assert urls.match(path) == ("utilities.page", {"tool": tool})
    assert client.get("/utilities/missing/").status_code == 404


def test_adapter_parity(client):
    source = "**Bold** 🌿\n\n- [x] {{ runid }}\n\n~~old~~\n\n<script>example</script>"
    response = post(client, json={"markdown": source})
    assert response.status_code == 200
    assert response.json == {"html": render_markdown(source)}
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("body", [b"[", b"{}", b'{"markdown":42}', b'{"markdown":"\\ud800"}'])
def test_invalid_body(client, body):
    response = post(client, data=body, content_type="application/json")
    assert response.status_code == 400
    assert response.json["error"]["message"]
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("source", ["x" * (MAX_BYTES + 1), "&" * (MAX_BYTES // 4)])
def test_size_limits(client, source):
    response = post(client, json={"markdown": source})
    assert response.status_code == 413
    assert response.headers["Cache-Control"] == "no-store"


def test_envelope_before_json(client):
    response = post(client, data=b"[" * (MAX_BYTES + 4097), content_type="application/json")
    assert response.status_code == 413


@pytest.mark.parametrize("headers", [{}, {"X-CSRFToken": "invalid"}])
def test_csrf_rejection_has_no_store(client, headers):
    response = client.post("/utilities/md-to-html/convert", headers=headers, json={"markdown": "private"})
    assert response.status_code == 400
    assert response.headers["Cache-Control"] == "no-store"


def test_form_body_rejected_before_csrf_reads_it(client):
    from io import BytesIO

    class UnreadBody(BytesIO):
        def readinto(self, buffer):
            pytest.fail("The multipart body was read before rejection")

    for length, expected in ((100, 400), (MAX_BYTES + 4097, 413)):
        response = client.open(
            "/utilities/md-to-html/convert",
            method="POST",
            environ_overrides={
                "CONTENT_TYPE": "multipart/form-data; boundary=example",
                "CONTENT_LENGTH": str(length),
                "wsgi.input": UnreadBody(b""),
            },
        )
        assert response.status_code == expected
        assert response.headers["Cache-Control"] == "no-store"


def test_channel_calculator_bookmark_and_project_link(client):
    from pathlib import Path
    from types import SimpleNamespace

    from bs4 import BeautifulSoup
    from flask import url_for

    root = Path(__file__).resolve().parents[2] / "wepppy"
    app = client.application
    app.template_folder = str(root / "weppcloud/templates")
    app.static_folder = str(root / "weppcloud/static")
    app.add_url_rule("/", endpoint="weppcloud_site.index")
    app.add_url_rule("/interfaces/", endpoint="weppcloud_site.interfaces")
    app.jinja_env.globals["static_url"] = lambda filename: url_for("static", filename=filename)

    path = "/utilities/channel-critical-shear/"
    with app.test_request_context(environ_overrides={"SCRIPT_NAME": "/weppcloud"}):
        template = app.jinja_env.get_template("controls/wepp_pure_advanced_options/channels.htm")
        for options in ({}, {"tcr_opts": None}, {"tcr_opts": SimpleNamespace(taumin=30)}):
            html = template.render(
                wepp=SimpleNamespace(**options), critical_shear_options=[], hasattr=hasattr,
                usersum_doc_link=lambda *args: "",
            )
            links = BeautifulSoup(html, "html.parser").select(f'a[href="/weppcloud{path}"]')
            assert len(links) == int("tcr_opts" in options)
            if links:
                assert links[0]["target"] == "_blank"
                assert {"noopener", "noreferrer"} <= set(links[0]["rel"])
                assert ".xlsx" not in html

    response = client.get(path)
    assert response.status_code == 200
    page = BeautifulSoup(response.data, "html.parser")
    assert page.h1.get_text(strip=True) == "Variable Channel Critical Shear Calculator"
    assert page.select_one('a[aria-current="page"]')["href"] == path
    assert len(page.select('input[type="number"]')) == 12
    workbook = page.select_one('a[href$=".xlsx"]')["href"]
    original = root / "wepp/soils/resources/ChannelCriticalShear_Vs_ChannelSlope.xlsx"
    assert client.get(workbook).data == original.read_bytes()
