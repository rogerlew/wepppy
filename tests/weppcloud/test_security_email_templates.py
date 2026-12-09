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
