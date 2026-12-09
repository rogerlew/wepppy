
from wepppy.observability.safe_logging import install as install_safe_logging
from wepppy.observability.secret_profiles import WEB
install_safe_logging(WEB)
# Copyright (c) 2016-, University of Idaho
# All rights reserved.
#
# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

import logging
import os
from types import MethodType
from datetime import datetime
from glob import glob
from os.path import exists as _exists
from os.path import join as _join
from os.path import split as _split

import awesome_codename

from werkzeug.middleware.proxy_fix import ProxyFix

from flask import (
    Flask, flash, jsonify, g, redirect, request, url_for
)

from sqlalchemy import func

from flask_sqlalchemy import SQLAlchemy
from flask_security import (
    Security, SQLAlchemyUserDatastore,
    UserMixin, RoleMixin
)

from flask_mail import Mail
from flask_session import Session
from flask_session.sessions import RedisSessionInterface
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFError, CSRFProtect

from wepppy.nodb.core import Ron
from wepppy.observability.correlation import (
    CORRELATION_ID_HEADER,
    bind_correlation_id,
    current_correlation_id,
    generate_correlation_id,
    reset_correlation_id,
)
from wepppy.rq.auth_actor import install_rq_auth_actor_hook
from wepppy.weppcloud.utils.assets import resolve_asset_version
from wepppy.weppcloud.utils.helpers import get_wd
from wepppy.weppcloud.utils.agent_auth import init_agent_jwt
from wepppy.weppcloud.utils.oauth import utc_now
from wepppy.weppcloud.profile_coverage import init_profile_coverage

from wepppy.weppcloud._jinja_filters import register_jinja_filters
from wepppy.weppcloud._blueprints_context import register_blueprints
from wepppy.weppcloud._context_processors import register_context_processors
from wepppy.weppcloud._config_app import config_app
from wepppy.weppcloud._config_logging import config_logging
from wepppy.weppcloud.auth_forms import ExtendedLoginForm, ExtendedRegisterForm
from wepppy.weppcloud.session_migration import MigratingRedisSessionInterface

config_logging(logging.INFO)
logger = logging.getLogger(__name__)

from wepppy.weppcloud.request import PayloadRequest
from wepppy.weppcloud.routes.utilities import bound_markdown_request

app = Flask(__name__)
app.request_class = PayloadRequest
config_app(app)
app.before_request(bound_markdown_request)
csrf = CSRFProtect(app)
init_agent_jwt(app)
init_profile_coverage(app)
install_rq_auth_actor_hook()
asset_version = resolve_asset_version()
app.config.setdefault("ASSET_VERSION", asset_version)
os.environ.setdefault("ASSET_VERSION", str(app.config["ASSET_VERSION"]))

# Flask 3 removed the legacy attribute that older extensions (Flask-Session)
# still reference; reintroduce it for compatibility.
if not hasattr(app, "session_cookie_name"):
    app.session_cookie_name = app.config.get("SESSION_COOKIE_NAME", "session")

# Configure ProxyFix middleware to handle reverse proxy headers
# This ensures Flask correctly interprets X-Forwarded-* headers when
# running behind a reverse proxy (nginx, Apache, etc.)
# x_for=1: Trust X-Forwarded-For for client IP
# x_proto=1: Trust X-Forwarded-Proto for scheme (http/https)  
# x_host=1: Trust X-Forwarded-Host for hostname
# x_port=1: Trust X-Forwarded-Port for port
# x_prefix=1: Trust X-Forwarded-Prefix for URL prefix
app.wsgi_app = ProxyFix(
    app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1, x_prefix=1
)

_CORRELATION_TOKEN_KEY = "_correlation_token"


@app.before_request
def _bind_request_correlation_id() -> None:
    correlation_id, token = bind_correlation_id(request.headers.get(CORRELATION_ID_HEADER))
    g.correlation_id = correlation_id
    setattr(g, _CORRELATION_TOKEN_KEY, token)


@app.after_request
def _emit_request_correlation_id(response):
    correlation_id = (
        getattr(g, "correlation_id", None)
        or current_correlation_id()
        or generate_correlation_id()
    )
    response.headers[CORRELATION_ID_HEADER] = correlation_id
    return response


@app.after_request
def _set_query_page_credentials(response):
    from wepppy.weppcloud.utils.query_cookie import set_page_query_cookie
    return set_page_query_cookie(response)


@app.before_request
def _protect_declarative_project():
    values = request.view_args or {}
    runid = values.get("runid")
    config = values.get("config")
    if not runid or not config:
        return None
    view = app.view_functions.get(request.endpoint)
    changes_project = (request.method in {"POST", "PUT", "PATCH", "DELETE"}
                       or "/tasks/" in request.path or "/bootstrap/" in request.path
                       or getattr(view, "_requires_run_lifecycle_fence", False))
    if not changes_project:
        return None
    from wepppy.declarative.records import ProtectedProjectError, marker
    from wepppy.weppcloud.utils.helpers import authorize
    try:
        admission = marker(get_wd(runid))
    except ProtectedProjectError:
        admission = True
    if admission is None:
        return None
    authorize(runid, config)
    return jsonify({"error": {"code": "declarative_protected",
                              "message": "Declarative projects are protected from editing"}}), 409


@app.teardown_request
def _reset_request_correlation_id(_exception: BaseException | None) -> None:
    token = getattr(g, _CORRELATION_TOKEN_KEY, None)
    if token is None:
        return
    reset_correlation_id(token)
    setattr(g, _CORRELATION_TOKEN_KEY, None)


@app.errorhandler(CSRFError)
def _handle_csrf_error(exc: CSRFError):
    if request.endpoint == "security_oauth.disconnect":
        flash("Your session expired. Please refresh the page and try again.", "warning")
        return redirect(url_for("user.profile"))

    wants_json = (
        request.path.startswith("/api/")
        or request.path.startswith("/runs/")
        or request.is_json
        or request.accept_mimetypes.best == "application/json"
    )
    if wants_json:
        response = jsonify(
            {
                "error": {
                    "message": "CSRF token missing or invalid.",
                    "code": "csrf_failed",
                    "details": exc.description,
                }
            }
        )
        response.status_code = 400
        return response

    return exc

# Setup Flask-Security
# Create database connection object
db = SQLAlchemy(app)

from wepppy.weppcloud.run_catalog.schema import catalog_table
from wepppy.nodb.persistence_events import initialize_project_commits

run_catalog_table = catalog_table(db.metadata)

from wepppy.weppcloud.notifications.schema import notification_tables
notification_table, notification_recipient_table = notification_tables(db.metadata)
initialize_project_commits()

# Define models
roles_users = db.Table(
    'roles_users',
    db.Column('user_id', db.Integer(), db.ForeignKey('user.id')),
    db.Column('role_id', db.Integer(), db.ForeignKey('role.id'))
)

runs_users = db.Table(
    'runs_users',
    db.Column('user_id', db.Integer(), db.ForeignKey('user.id'), primary_key=True),
    db.Column('run_id', db.Integer(), db.ForeignKey('run.id'), primary_key=True)
)

# Represents a WEPPcloud run
class Run(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    runid = db.Column(db.String(255), unique=True)
    date_created = db.Column(db.DateTime())
    owner_id = db.Column(db.String(255))
    config = db.Column(db.String(255))
    last_modified = db.Column(db.DateTime(), nullable=True)
    last_accessed = db.Column(db.DateTime(), nullable=True)
    bootstrap_disabled = db.Column(db.Boolean(), default=False, nullable=False)

    @property
    def valid(self):
        wd = self.wd
        if not _exists(wd):
            return False

        if not _exists(_join(wd, 'ron.nodb')):
            return False

        return True

    def __eq__(self, other):
        return (self.runid == other or
                self.runid == getattr(other, 'runid', None))

    def __ne__(self, other):
        return not self.__eq__(other)

    def __hash__(self):
        return self.runid

    @property
    def wd(self):
        return get_wd(self.runid)

    @property
    def _owner(self):
        if self.owner_id is None:
            return None

        return User.query.filter(User.id == self.owner_id).first()

    @property
    def owner(self):
        _owner = self._owner
        if _owner:
            return _owner.email or f"User {_owner.id}"
        else:
            return '<anonymous>'

    @property
    def meta(self):
        wd = self.wd
        try:
            ron = Ron.getInstance(wd)
        except (FileNotFoundError, OSError, ValueError):
            return None
        except Exception:
            logger.exception("Unexpected error loading Ron for Run.meta wd=%s", wd)
            return None

        return dict(owner=self.owner,
                    runid=self.runid,
                    date_created=self.date_created,
                    last_modified=self.last_modified,
                    owner_id=self.owner_id,
                    config=self.config,
                    name=ron.name,
                    scenario=ron.scenario,
                    readonly=ron.readonly)


def _seed_registered_run_catalog(mapper, connection, run):
    if os.getenv("WEPPCLOUD_RUN_CATALOG_WRITE_MODE", "timestamp_only") == "catalog":
        from wepppy.weppcloud.run_catalog.repository import seed
        seed(connection, run_id=run.id)


from sqlalchemy import event as sqlalchemy_event
sqlalchemy_event.listen(Run, "after_insert", _seed_registered_run_catalog)


class RunMigration(db.Model):
    """Provenance and migration tracking for imported runs."""

    __tablename__ = "run_migrations"

    id = db.Column(db.Integer(), primary_key=True)
    runid = db.Column(db.String(255), nullable=False)
    config = db.Column(db.String(255), nullable=False)
    local_path = db.Column(db.String(1024), nullable=False)
    source_host = db.Column(db.String(255), nullable=True)
    original_url = db.Column(db.String(1024), nullable=True)
    pulled_at = db.Column(db.DateTime(timezone=True), nullable=True)
    owner_email = db.Column(db.String(255), nullable=True)
    version_at_pull = db.Column(db.Integer(), nullable=True)
    traits_detected = db.Column(db.JSON, nullable=True)
    last_migration_version = db.Column(db.Integer(), nullable=True)
    last_status = db.Column(db.String(64), nullable=True)
    archive_before = db.Column(db.String(255), nullable=True)
    archive_after = db.Column(db.String(255), nullable=True)
    is_fixture = db.Column(db.Boolean(), default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    __table_args__ = (
        db.UniqueConstraint("runid", "config", name="uq_run_migrations_runid_config"),
        db.Index("ix_run_migrations_runid_config", "runid", "config"),
    )


class Role(db.Model, RoleMixin):
    id = db.Column(db.Integer(), primary_key=True)
    name = db.Column(db.String(80), unique=True)
    description = db.Column(db.String(255))


class OAuthAccount(db.Model):
    __tablename__ = "oauth_account"

    id = db.Column(db.Integer(), primary_key=True)
    user_id = db.Column(
        db.Integer(),
        db.ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider = db.Column(db.String(50), nullable=False)
    provider_uid = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255))
    access_token = db.Column(db.Text)
    refresh_token = db.Column(db.Text)
    token_type = db.Column(db.String(50))
    token_expiry = db.Column(db.DateTime(timezone=True))
    scopes = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "provider", "provider_uid", name="uq_oauth_account_provider_uid"
        ),
        db.Index("ix_oauth_account_user_id", "user_id"),
    )

    def __repr__(self):
        return (
            f"<OAuthAccount provider={self.provider!r} "
            f"user_id={self.user_id!r} provider_uid={self.provider_uid!r}>"
        )


class User(db.Model, UserMixin):
    fs_uniquifier = db.Column(db.String(64), unique=True, nullable=False)
    __table_args__ = (db.Index("uq_user_normalized_login_email", db.func.lower(db.func.trim(db.column("email"))), unique=True),)

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True)
    first_name = db.Column(db.String(255))
    last_name = db.Column(db.String(255))
    password = db.Column(db.String(255))
    active = db.Column(db.Boolean())
    confirmed_at = db.Column(db.DateTime())
    account_kind = db.Column(db.String(16), nullable=False, default="shared", server_default="shared")
    contact_email = db.Column(db.String(255))
    local_credential_state = db.Column(db.String(16), nullable=False, default="legacy", server_default="legacy")
    mailbox_verified_email = db.Column(db.String(255))
    mailbox_verified_at = db.Column(db.DateTime(timezone=True))
    verification_nonce = db.Column(db.String(64))
    verification_sent_at = db.Column(db.DateTime(timezone=True))

    @property
    def display_email(self):
        return self.contact_email if self.account_kind == "cilogon" else self.email


    last_login_at = db.Column(db.DateTime())
    current_login_at = db.Column(db.DateTime())
    last_login_ip = db.Column(db.String(255))
    current_login_ip = db.Column(db.String(255))
    login_count = db.Column(db.Integer)

    roles = db.relationship('Role', secondary=roles_users,
                            backref=db.backref('users', lazy='dynamic'))

    runs = db.relationship('Run', secondary=runs_users, lazy='subquery',
                           backref=db.backref('users', lazy=True))
    oauth_accounts = db.relationship(
        "OAuthAccount",
        backref="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    user_preferences = db.relationship(
        "UserPreferences",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# Register the same account metadata consumed by non-Flask feature decisions.
from wepppy.weppcloud.utils.feature_access_schema import feature_access_tables

_feature_access_tables = feature_access_tables(db.metadata)


class FeatureAccessGroup(db.Model):
    __table__ = _feature_access_tables[0]


class FeatureAccessMembership(db.Model):
    __table__ = _feature_access_tables[1]


class FeatureAccessEvent(db.Model):
    __table__ = _feature_access_tables[2]


class OnboardingAcceptance(db.Model):
    __table__ = _feature_access_tables[3]


class UserPreferences(db.Model):
    __tablename__ = "user_preferences"

    user_id = db.Column(
        db.Integer(),
        db.ForeignKey("user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    unit_system = db.Column(
        db.String(16),
        nullable=False,
        default="config",
        server_default="config",
    )
    wbt_boundary_touch_behavior = db.Column(
        db.String(16),
        nullable=False,
        default="config",
        server_default="config",
    )
    internal_access_membership_notifications = db.Column(
        db.Boolean(), nullable=False, default=True, server_default=db.true(),
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=db.func.now(),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
        server_default=db.func.now(),
    )

    user = db.relationship("User", back_populates="user_preferences")

    __table_args__ = (
        db.CheckConstraint(
            "unit_system IN ('config', 'si', 'english')",
            name="ck_user_preferences_unit_system",
        ),
        db.CheckConstraint(
            "wbt_boundary_touch_behavior IN ('config', 'warn', 'error')",
            name="ck_user_preferences_wbt_boundary_touch_behavior",
        ),
    )

def get_all_runs():
    return [run for run in Run.query.order_by(Run.date_created).all()]

def get_run_owners(runid):
    return User.query.filter(User.runs.any(Run.runid == runid)).all()

class WeppCloudUserDatastore(SQLAlchemyUserDatastore):
    def __init__(self, _db, user_model, role_model, run_model):
        SQLAlchemyUserDatastore.__init__(self, _db, user_model, role_model)
        self.run_model = run_model

    def create_run(self, runid, config, user: User, date_created=None):
        if user.is_anonymous:
            owner_id = None
        else:
            owner_id = user.id

        if date_created is None:
            date_created = datetime.now()

        run = self.run_model(runid=runid, config=config,
                             owner_id=owner_id, date_created=date_created)
        run0 = self.put(run)
        self.commit()

        if owner_id is not None:
            self.add_run_to_user(user, run)

        return run0

    def delete_run(self, run: Run):
        self.delete(run)
        self.commit()

    def add_run_to_user(self, user: User, run: Run):
        """Adds a run to a user.

        :param user: The user to manipulate
        :param run: The run to remove from the user
        """
        user.runs.append(run)
        self.put(user)
        self.commit()

        return True

    def remove_run_to_user(self, user: User, run: Run):
        """Removes a run from a user.

        :param user: The user to manipulate
        :param run: The run to add to the user
        """
        if run in user.runs:
            user.runs.remove(run)
            self.put(user)
            self.commit()
        return True

    def find_oauth_account(self, provider: str, provider_uid: str):
        return OAuthAccount.query.filter_by(
            provider=provider, provider_uid=provider_uid
        ).first()

    def find_user_by_oauth(self, provider: str, provider_uid: str):
        account = self.find_oauth_account(provider, provider_uid)
        return account.user if account else None

    def link_oauth_account(
        self,
        user: User,
        provider: str,
        provider_uid: str,
        **attributes,
    ):
        account = self.find_oauth_account(provider, provider_uid)
        if account and account.user_id != user.id:
            raise ValueError("OAuth identity already linked to a different user")

        if account is None:
            account = OAuthAccount(
                user=user,
                provider=provider,
                provider_uid=provider_uid,
            )
            self.db.session.add(account)

        for key, value in attributes.items():
            setattr(account, key, value)

        account.updated_at = utc_now()
        self.commit()
        return account

    def unlink_oauth_account(self, user: User, provider: str):
        account = OAuthAccount.query.filter_by(
            provider=provider, user_id=user.id
        ).first()
        if not account:
            return None
        self.db.session.delete(account)
        self.commit()
        return account

user_datastore = WeppCloudUserDatastore(db, User, Role, Run)

migrate = Migrate(app, db, directory='/workdir/wepppy/wepppy/weppcloud/migrations')

security = Security(app, user_datastore,
                    login_form=ExtendedLoginForm,
                    register_form=ExtendedRegisterForm,
                    confirm_register_form=ExtendedRegisterForm)

from wepppy.weppcloud.account_security import init_account_security
init_account_security(app, user_datastore)

mail = Mail(app)
session_manager = Session(app)

# Ensure Flask-Session always provides string cookie values; Werkzeug 3+ rejects bytes.
if isinstance(app.session_interface, RedisSessionInterface):
    app.session_interface = MigratingRedisSessionInterface.from_interface(
        app.session_interface
    )
    original_save_session = app.session_interface.save_session

    def _save_session_with_str_cookies(self, flask_app, session, response):
        original_set_cookie = response.set_cookie

        def _safe_set_cookie(key, value="", *args, **kwargs):
            if isinstance(value, bytes):
                value = value.decode("utf-8")
            if "value" in kwargs and isinstance(kwargs["value"], bytes):
                kwargs["value"] = kwargs["value"].decode("utf-8")
            return original_set_cookie(key, value, *args, **kwargs)

        response.set_cookie = _safe_set_cookie
        try:
            return original_save_session(flask_app, session, response)
        finally:
            response.set_cookie = original_set_cookie

    app.session_interface.save_session = MethodType(
        _save_session_with_str_cookies,
        app.session_interface,
    )

register_jinja_filters(app)
from wepppy.weppcloud.routes._run_config import register_run_config_hooks
register_run_config_hooks(app)
register_blueprints(app)
# forward_auth boundary endpoint is non-browser infrastructure traffic.
from wepppy.weppcloud.routes.bootstrap import register_csrf_exemptions as register_bootstrap_csrf_exemptions
from wepppy.weppcloud.routes.weppcloud_site import register_csrf_exemptions as register_site_csrf_exemptions

register_bootstrap_csrf_exemptions(csrf)
register_site_csrf_exemptions(csrf)
if "test_bp" in app.blueprints:
    from wepppy.weppcloud.routes.test_bp import register_csrf_exemptions as register_test_csrf_exemptions
    register_test_csrf_exemptions(csrf)
register_context_processors(app, get_all_runs, User, Run)
