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
