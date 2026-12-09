from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from flask import Flask, render_template

pytestmark = pytest.mark.unit


def test_security_email_templates_render() -> None:
    template_root = Path(__file__).resolve().parents[2] / "wepppy" / "weppcloud" / "templates"
    app = Flask(__name__, template_folder=str(template_root))
    app.jinja_env.globals["url_for_security"] = (
        lambda endpoint, _external=True: f"https://wepp.cloud/weppcloud/{endpoint}"
    )

    context = {
        "user": SimpleNamespace(email="user@example.com", username="existing_user"),
        "security": SimpleNamespace(confirmable=True, recoverable=True),
        "confirmation_link": "https://wepp.cloud/weppcloud/confirm/demo-token",
        "confirmation_token": "demo-token",
        "reset_link": "https://wepp.cloud/weppcloud/reset/demo-token",
        "reset_token": "demo-token",
        "recovery_link": "https://wepp.cloud/weppcloud/forgot",
        "email": "new-user@example.com",
        "username": "existing_user",
        "verification_link": "https://wepp.cloud/weppcloud/account/email/confirm/demo-token",
        "setup_password": False,
    }

    templates = [
        "security/email/account_verification.html",
        "security/email/account_verification.txt",
        "security/email/change_notice.html",
        "security/email/change_notice.txt",
        "security/email/confirmation_instructions.html",
        "security/email/confirmation_instructions.txt",
        "security/email/reset_instructions.html",
        "security/email/reset_instructions.txt",
        "security/email/reset_notice.html",
        "security/email/reset_notice.txt",
        "security/email/welcome.html",
        "security/email/welcome.txt",
        "security/email/welcome_existing.html",
        "security/email/welcome_existing.txt",
        "security/email/welcome_existing_username.html",
        "security/email/welcome_existing_username.txt",
    ]

    with app.app_context():
        for template_name in templates:
            rendered = render_template(template_name, **context)
            assert rendered.strip()
            if template_name.endswith(".html"):
                assert rendered.count("<h1 ") == 1
                assert ">WEPPcloud<" in "".join(rendered.split())

        for setup, action_label in ((False, "Verify email"), (True, "Verify email and set password")):
            rendered = render_template(
                "security/email/account_verification.html", **(context | {"setup_password": setup})
            )
            assert f">{action_label}</a>" in rendered
            url = context["verification_link"]
            assert rendered.count(f'href="{url}"') == 2
            assert f">{url}</a>" in rendered
            text = render_template(
                "security/email/account_verification.txt", **(context | {"setup_password": setup})
            )
            assert url in text and "Opening the link alone does not make any changes." in text


def test_security_html_email_templates_escape_identity_values() -> None:
    template_root = Path(__file__).resolve().parents[2] / "wepppy" / "weppcloud" / "templates"
    app = Flask(__name__, template_folder=str(template_root))
    app.jinja_env.globals["url_for_security"] = (
        lambda endpoint, _external=True: f"https://wepp.cloud/weppcloud/{endpoint}"
    )
    hostile = '<img src=x onerror="window.pwned=true">'
    context = {
        "user": SimpleNamespace(email=hostile, username=hostile),
        "security": SimpleNamespace(confirmable=True, recoverable=True),
        "confirmation_link": "https://wepp.cloud/confirm/token",
        "reset_link": "https://wepp.cloud/reset/token",
        "recovery_link": "https://wepp.cloud/forgot",
        "email": hostile,
        "username": hostile,
    }
    templates = {
        "security/email/change_notice.html": (),
        "security/email/confirmation_instructions.html": (
            context["confirmation_link"],
        ),
        "security/email/reset_instructions.html": (context["reset_link"],),
        "security/email/reset_notice.html": (),
        "security/email/welcome.html": (context["confirmation_link"],),
        "security/email/welcome_existing.html": (context["recovery_link"],),
        "security/email/welcome_existing_username.html": (),
    }

    with app.app_context():
        for template_name, required_links in templates.items():
            rendered = render_template(template_name, **context)
            assert hostile not in rendered
            assert "&lt;img src=x onerror=" in rendered
            assert "window.pwned=true" in rendered
            for required_link in required_links:
                assert required_link in rendered


@pytest.mark.parametrize(
    ("title", "message", "reason"),
    [
        ("Internal access statement accepted", "You accepted statement version internal-2026-10-01.", None),
        ("Group membership added", "You were added to Palouse Agriculture.", "Please review <field> & {{ 2 + 2 }}."),
        ("Group membership removed", "You were removed from Palouse Agriculture.", "The field trial has ended."),
    ],
)
def test_internal_access_email_matches_plain_text(title: str, message: str, reason: str | None) -> None:
    from markupsafe import escape

    template_root = Path(__file__).resolve().parents[2] / "wepppy" / "weppcloud" / "templates"
    app = Flask(__name__, template_folder=str(template_root))
    context = {
        "title": title,
        "address": "researcher@example.org",
        "message": message,
        "reason": reason,
        "profile_url": "https://wepp.cloud/weppcloud/profile#internal-access-heading",
    }
    with app.app_context():
        html = render_template("security/email/internal_access_notice.html", **context)
        text = render_template("security/email/internal_access_notice.txt", **context)

    assert html.count("<h1 ") == 1
    assert ">WEPPcloud<" in "".join(html.split())
    for rendered in (html, text):
        for value in (title, message, context["address"], context["profile_url"]):
            assert value in rendered
        assert ("Reason from your administrator" in rendered) == bool(reason)
        assert ("turn off group membership notifications" in rendered) == bool(reason)
    assert html.count(f'href="{context["profile_url"]}"') == 2
    if reason:
        assert escape(reason) in html
        assert "<field>" not in html
        assert reason in text

    with app.app_context():
        for extension in ("html", "txt"):
            unlinked = render_template(
                f"security/email/internal_access_notice.{extension}", **(context | {"profile_url": None})
            )
            assert "Open Profile in WEPPcloud and go to Internal feature access." in unlinked
            assert 'href="' not in unlinked
