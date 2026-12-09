"""Run in access-visual-web's isolated fixture network with the candidate mounted."""

import json
import os
import socketserver
import threading
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from pathlib import Path
from uuid import uuid4

import requests
import sqlalchemy as sa
import urllib3
from bs4 import BeautifulSoup
from werkzeug.serving import make_server

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
out = Path("/visual/acceptance")
out.mkdir(exist_ok=True)
mail = []


class MailSink(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"220 acceptance.invalid ESMTP\r\n")
        while line := self.rfile.readline():
            command = line.split()[0].upper()
            if command == b"DATA":
                self.wfile.write(b"354 Send data\r\n")
                parts = []
                while (part := self.rfile.readline()) != b".\r\n":
                    if not part:
                        raise RuntimeError("Incomplete SMTP body")
                    parts.append(part[1:] if part.startswith(b"..") else part)
                mail.append(b"".join(parts))
            elif command == b"QUIT":
                self.wfile.write(b"221 bye\r\n")
                break
            self.wfile.write(b"250 ok\r\n")


sink = socketserver.ThreadingTCPServer(("127.0.0.1", 0), MailSink)
threading.Thread(target=sink.serve_forever, daemon=True).start()
schema = "access_acceptance_" + uuid4().hex
uri = sa.engine.make_url(os.environ["SQLALCHEMY_DATABASE_URI"])
if str(uri) != "postgresql://visual@postgres/access_visual":
    raise RuntimeError("Expected the disposable visual fixture database")
engine = sa.create_engine(uri)
with engine.begin() as conn:
    conn.execute(sa.schema.CreateSchema(schema))
os.environ["SQLALCHEMY_DATABASE_URI"] = uri.update_query_dict(
    {"options": "-csearch_path=" + schema}
).render_as_string(hide_password=False)
os.environ["SITE_PREFIX"] = ""
records = []
session_ids = []
srv = None
try:
    from wepppy.weppcloud import configuration

    configuration._resolve_mail_config = lambda: dict(
        MAIL_SERVER="127.0.0.1",
        MAIL_PORT=sink.server_address[1],
        MAIL_USE_TLS=False,
        MAIL_USE_SSL=False,
        SECURITY_EMAIL_SENDER="access@example.test",
    )
    from wepppy.weppcloud.app import app, db, user_datastore
    from wepppy.weppcloud.feature_registry.runtime import access_registry_by_id
    from wepppy.weppcloud.utils.feature_access_store import FeatureAccessStore
    from wepppy.weppcloud.utils.feature_access_web import INTERNAL_STATEMENT_VERSION

    app.config["SERVER_NAME"] = None
    app.session_interface.key_prefix = schema + ":"
    app.config["OAUTH_REDIRECT_HOST"] = "wepp.example.test"
    with app.app_context():
        db.create_all()
        admin_role = user_datastore.create_role(name="Admin")
        user_role = user_datastore.create_role(name="User")
        addresses = ["admin@example.test", "casey@example.test", "jordan@example.test"]
        accounts = [
            user_datastore.create_user(
                email=address,
                active=True,
                roles=[role],
                confirmed_at=datetime.now(timezone.utc),
                mailbox_verified_email=address,
                mailbox_verified_at=datetime.now(timezone.utc),
                first_name=first,
                last_name="Rivera",
            )
            for address, role, first in zip(
                addresses,
                [admin_role, user_role, user_role],
                ["Morgan", "Casey", "Jordan"],
            )
        ]
        db.session.commit()
        target = accounts[1].id
        FeatureAccessStore(db.engine).seed_groups(
            tuple(access_registry_by_id().values())
        )
    srv = make_server("127.0.0.1", 0, app, threaded=True, ssl_context="adhoc")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    origin = f"https://127.0.0.1:{srv.server_port}"

    def get(sess, path):
        result = sess.get(origin + path, timeout=10, allow_redirects=False)
        assert result.status_code == 200, (
            path,
            result.status_code,
            result.headers.get("Location"),
            result.text[:280],
        )
        return result

    def token(html):
        document = BeautifulSoup(html, "html.parser")
        return document.select_one("meta[name=csrf-token]")["content"]

    def signin(address):
        client = requests.Session()
        client.verify = False
        from flask import session
        from flask_security.utils import login_user
        from wepppy.weppcloud.app import User

        with app.test_request_context("/"):
            account = User.query.filter_by(email=address).one()
            login_user(account, remember=False)
            payload = dict(session)
        with app.test_client() as fixture_client:
            with fixture_client.session_transaction() as persisted:
                persisted.update(payload)
                session_ids.append(persisted.sid)
            cookie = fixture_client.get_cookie(app.config["SESSION_COOKIE_NAME"])
            client.cookies.set(cookie.key, cookie.value, domain="127.0.0.1", path="/")
        return client

    admin, user, other = (signin(a) for a in addresses)
    csrf_admin = token(get(admin, "/admin/feature-access").text)
    csrf_user = token(get(user, "/profile").text)

    def post(client, csrf, path, data):
        r = client.post(
            origin + path,
            json=data,
            headers={"Referer": origin + path, "X-CSRFToken": csrf},
            timeout=10,
        )
        assert r.status_code == 200, (path, r.status_code, r.text[:350])
        return r.json()["result"]

    def group(op, reason):
        return post(
            admin,
            csrf_admin,
            "/admin/feature-access/memberships",
            dict(
                user_id=target,
                group_key="palouse-agriculture",
                operation=op,
                reason=reason,
            ),
        )

    def ack():
        return post(
            user,
            csrf_user,
            "/profile/internal-access/acknowledge",
            dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION),
        )

    def preference(enabled):
        field = "internal_access_membership_notifications"
        form = [("csrf_token", csrf_user), (field, "off")]
        if enabled:
            form.append((field, "on"))
        r = user.post(
            origin + "/profile/notifications",
            data=form,
            headers={"Referer": origin + "/profile"},
            allow_redirects=False,
        )
        assert r.status_code == 303, (r.status_code, r.text[:300])
        html = BeautifulSoup(get(user, "/profile").text, "html.parser")
        box = html.select_one(f"input[type=checkbox][name={field}]")
        assert box is not None and box.has_attr("checked") == enabled

    def verify(stage, count, kind=None, phrase=None):
        html = get(user, "/notifications").text
        rows = BeautifulSoup(html, "html.parser").select("input[data-notification-id]")
        assert len(rows) == count, (stage, len(rows), count)
        assert (
            get(user, "/api/notifications/unread-count").json()["Content"][
                "unread_count"
            ]
            == count
        )
        assert len(mail) == count, (stage, len(mail), count)
        for client in (admin, other):
            cross = get(client, "/notifications").text
            assert "data-notification-id=" not in cross
        record = {
            "stage": stage,
            "recipient_inbox": len(rows),
            "smtp_messages": len(mail),
            "other_and_admin_inboxes": 0,
        }
        if kind:
            mime = BytesParser(policy=policy.default).parsebytes(mail[-1])
            assert [str(a) for a in mime["To"].addresses] == [addresses[1]]
            plain = mime.get_body(preferencelist=("plain",)).get_content()
            rich = mime.get_body(preferencelist=("html",)).get_content()
            rendered = BeautifulSoup(rich, "html.parser")
            assert (
                phrase in plain
                and phrase in rendered.get_text()
                and phrase in BeautifulSoup(html, "html.parser").get_text()
            )
            assert rendered.find("pilot") is None
            assert all(
                link["href"].startswith("https://wepp.example.test/")
                for link in rendered.select("a[href]")
            )
            assert [
                p.get_content_type() for p in mime.walk() if not p.is_multipart()
            ] == ["text/plain", "text/html"]
            (out / (kind + ".html")).write_text(rich)
            record.update(
                subject=str(mime["Subject"]),
                content_types=["text/plain", "text/html"],
                reason_or_version_exact=True,
            )
        records.append(record)
        return html

    reason_add = "Evaluate WEPP-WQ for the Palouse Agriculture field study."
    reason_remove = "The field study is complete & the <pilot> data review has closed."
    assert group("add", reason_add)["changed"]
    verify("group added", 1, "added", reason_add)
    assert not group("add", reason_add)["changed"]
    verify("repeat grant", 1)
    preference(False)
    assert ack()["changed"]
    verify(
        "statement accepted while membership messages disabled",
        2,
        "accepted",
        INTERNAL_STATEMENT_VERSION,
    )
    assert not ack()["changed"]
    verify("repeat acceptance", 2)
    assert group("remove", reason_remove)["changed"]
    verify("opted-out removal", 2)
    assert group("add", reason_add)["changed"]
    verify("opted-out grant", 2)
    preference(True)
    assert group("remove", reason_remove)["changed"]
    h = verify("group removed after re-enabling messages", 3, "removed", reason_remove)
    (out / "inbox.html").write_text(h)
    assert not group("remove", reason_remove)["changed"]
    verify("repeat removal", 3)
    (out / "results.json").write_text(
        json.dumps(
            {"verified_at": datetime.now(timezone.utc).isoformat(), "stages": records},
            indent=2,
        )
        + "\n"
    )
    print("HTTP + SMTP acceptance passed", flush=True)
finally:
    if srv is not None:
        srv.shutdown()
        srv.server_close()
    for sid in session_ids:
        app.config["SESSION_REDIS"].delete(schema + ":" + sid)
    with engine.begin() as conn:
        conn.execute(sa.schema.DropSchema(schema, cascade=True))
    engine.dispose()
    sink.shutdown()
    sink.server_close()
