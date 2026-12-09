"""Render synthetic Profile and administrator pages using the production Flask routes."""
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa

# This script may only create data in the disposable visual-test database.
if os.environ.get("SQLALCHEMY_DATABASE_URI") != "postgresql://visual@postgres/access_visual":
    raise SystemExit("Use the isolated access_visual database.")
schema = "visual_" + uuid4().hex
engine = sa.create_engine(os.environ["SQLALCHEMY_DATABASE_URI"])
with engine.begin() as conn:
    conn.execute(sa.schema.CreateSchema(schema))
os.environ["PGOPTIONS"] = "-c search_path=" + schema

from flask import render_template
from wepppy.weppcloud.app import (
    app, db, User, Role, OAuthAccount, FeatureAccessGroup, FeatureAccessMembership,
)

out = Path("/visual")
with app.app_context():
    db.create_all()
    user = User(first_name="Avery", last_name="Taylor", email="avery@example.test",
                active=True, local_credential_state="enabled", fs_uniquifier=uuid4().hex,
                mailbox_verified_email="avery@example.test", mailbox_verified_at=datetime(2026, 12, 7, tzinfo=UTC))
    user.roles.append(Role(name="PowerUser"))
    admin = User(email="admin@example.test", active=True, fs_uniquifier=uuid4().hex,
                 roles=[Role(name="Admin")])
    basic = User(email="sam@example.test", active=True, fs_uniquifier=uuid4().hex)
    group = FeatureAccessGroup(key="palouse-agriculture", label="Palouse Agriculture")
    db.session.add_all([user, admin, basic, group])
    db.session.flush()
    db.session.add(FeatureAccessMembership(group_id=group.id, user_id=user.id))
    db.session.add(OAuthAccount(provider="github", provider_uid="synthetic", user_id=user.id))
    db.session.commit()
    pages = [
        (user.get_id(), "/profile", "profile"), (basic.get_id(), "/profile", "profile-basic"),
        (admin.get_id(), "/admin/feature-access", "admin"),
    ]
    with app.test_request_context():
        reference = render_template("security/email/reset_instructions.html", user=user,
                                    reset_link="https://wepp.example.test/reset/synthetic")
        (out / "reference.html").write_text(reference)

for account_id, path, name in pages:
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = account_id
        session["_fresh"] = True
    result = client.get(path)
    assert result.status_code == 200, (path, result.status_code, result.location)
    (out / (name + ".html")).write_bytes(result.data)

with engine.begin() as conn:
    conn.execute(sa.schema.DropSchema(schema, cascade=True))
engine.dispose()
