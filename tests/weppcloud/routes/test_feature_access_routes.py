"""FA-01 real PostgreSQL, Flask-Security sessions and CSRF transport tests."""
import importlib
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
from flask_mail import Mail
from flask_security import RoleMixin, SQLAlchemyUserDatastore, Security, UserMixin
from flask_security.utils import login_user, logout_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect, generate_csrf

from wepppy.weppcloud.account_security import account_email, mailbox_verified, account_security_bp
from wepppy.weppcloud.notifications.schema import notification_tables, notifications, recipients
from wepppy.weppcloud.configuration import _build_postgres_uri
from wepppy.weppcloud.feature_registry.schema import FULL_FEATURE_ACCESS_GROUP
from wepppy.weppcloud.feature_registry.runtime import access_registry_by_id
from wepppy.weppcloud.utils.feature_access import VerifiedPrincipal, FeatureResourceContext, evaluate_feature_access
from wepppy.weppcloud.utils.feature_access_schema import (
    acceptances,
    events,
    feature_access_tables,
    user_preferences,
    memberships,
    roles,
    roles_users,
)
from wepppy.weppcloud.utils.feature_access_store import FeatureAccessStore
from wepppy.weppcloud.utils.feature_access_web import (
    INTERNAL_STATEMENT_VERSION,
    POWERUSER_DECISION_RULE,
    POWERUSER_STATEMENT_VERSION,
)

pytestmark = [pytest.mark.routes, pytest.mark.integration]
URI = _build_postgres_uri()
TEMPLATES = Path(__file__).resolve().parents[3] / 'wepppy/weppcloud/templates'
ADMIN_URL = '/admin/feature-access/memberships'
ACK_URL = '/profile/internal-access/acknowledge'
POWERUSER_URL = '/profile/poweruser'
FEATURES = tuple(access_registry_by_id().values())


@pytest.fixture
def access_client(monkeypatch):
    schema = 'feature_access_routes_' + uuid4().hex
    admin_engine = sa.create_engine(URI, hide_parameters=True)
    with admin_engine.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
    app = Flask(__name__, template_folder=str(TEMPLATES))
    app.config.update(TESTING=True, SECRET_KEY=uuid4().hex, SECURITY_PASSWORD_SALT=uuid4().hex,
                      SQLALCHEMY_DATABASE_URI=URI, SECURITY_TRACKABLE=False,
                      SQLALCHEMY_ENGINE_OPTIONS={'connect_args': {'options': '-csearch_path=' + schema}},
                      SECURITY_UNAUTHORIZED_VIEW=None, SECURITY_CHANGEABLE=True, SECURITY_RECOVERABLE=True, SECURITY_SEND_PASSWORD_CHANGE_EMAIL=False)
    app.config.update(MAIL_SUPPRESS_SEND=True, SECURITY_EMAIL_SENDER='no-reply@example.test',
                      OAUTH_REDIRECT_HOST='accounts.example.test', SITE_PREFIX='/weppcloud')
    Mail(app)
    db = SQLAlchemy(app)
    association = db.Table('roles_users', db.Column('user_id', db.Integer, db.ForeignKey('user.id')),
                           db.Column('role_id', db.Integer, db.ForeignKey('role.id')))

    class Role(db.Model, RoleMixin):
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String, unique=True)
        description = db.Column(db.String)

    class User(db.Model, UserMixin):
        account_kind = db.Column(db.String, default="shared")
        local_credential_state = db.Column(db.String, default="legacy")
        contact_email = db.Column(db.String)
        mailbox_verified_at = db.Column(db.DateTime(timezone=True))
        mailbox_verified_email = db.Column(db.String)
        id = db.Column(db.Integer, primary_key=True)
        email = db.Column(db.String, unique=True)
        active = db.Column(db.Boolean, default=True)
        password = db.Column(db.String)
        fs_uniquifier = db.Column(db.String, unique=True, nullable=False)
        roles = db.relationship(Role, secondary=association)

    class OAuthAccount(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
        user = db.relationship(User, backref=db.backref('oauth_accounts', lazy='dynamic'))

    notification_tables(db.metadata)
    feature_access_tables(db.metadata)
    user_preferences.to_metadata(db.metadata)
    datastore = SQLAlchemyUserDatastore(db, User, Role)
    Security(app, datastore)

    @app.get('/test-login/<int:user_id>')
    def test_login(user_id):
        logout_user()
        login_user(db.session.get(User, user_id))
        db.session.commit()
        return 'ok'

    @app.get('/test-csrf')
    def csrf():
        return generate_csrf()

    @app.get('/', endpoint='weppcloud_site.index')
    def home():
        return 'home'

    @app.get('/config-builder', endpoint='weppcloud_site.config_builder')
    def builder():
        return 'builder'

    @app.get('/diagnostics', endpoint='weppcloud_site.diagnostics')
    def diagnostics():
        return 'diagnostics'

    @app.login_manager.unauthorized_handler
    def unauthorized():
        return 'unauthorized', 401

    @app.errorhandler(403)
    def forbidden(_error):
        return jsonify(error={'code': 'forbidden', 'message': 'forbidden'}), 403

    @app.errorhandler(CSRFError)
    def csrf_error(exc):
        return jsonify(error={'code': 'csrf_failed', 'message': exc.description}), 400

    app.register_blueprint(account_security_bp)
    app.jinja_env.globals.update(account_display_email=account_email,
                                account_mailbox_verified=mailbox_verified,
                                static_url=lambda path: '/static/' + path,
                                usersum_doc_link=lambda *args: args[-1])
    module = importlib.import_module('wepppy.weppcloud.app')
    monkeypatch.setattr(module, 'User', User)
    app.register_blueprint(importlib.import_module('wepppy.weppcloud.routes.admin').admin_bp)
    app.register_blueprint(importlib.import_module('wepppy.weppcloud.routes.user').user_bp)
    CSRFProtect(app)
    with app.app_context():
        db.create_all()
        admin_role = datastore.create_role(name='Admin')
        root_role = datastore.create_role(name='Root')
        poweruser_role = datastore.create_role(name='PowerUser')
        user_role = datastore.create_role(name='User')
        roles_by_user = {1: [admin_role], 2: [user_role], 3: [user_role], 4: [root_role], 5: [admin_role, root_role]}
        for n, granted_roles in roles_by_user.items():
            datastore.create_user(id=n, email='rogerlew@gmail.com' if n == 1 else f'user{n}@example.test',
                                  fs_uniquifier=uuid4().hex,
                                  roles=granted_roles)
        db.session.commit()
        engine = db.engine
        store = FeatureAccessStore(engine)
        store.seed_groups(FEATURES)
    try:
        yield app, app.test_client(), engine, store
    finally:
        with app.app_context():
            db.session.remove()
        engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(sa.schema.DropSchema(schema, cascade=True))
        admin_engine.dispose()


def login(fixture, user_id=1):
    assert fixture[1].get(f'/test-login/{user_id}').status_code == 200


def post(fixture, url=ADMIN_URL, payload=None, *, csrf=True, content_type='application/json'):
    token = fixture[1].get('/test-csrf').text if csrf else 'forged'
    return fixture[1].post(url, json=payload, headers={'X-CSRFToken': token}, content_type=content_type)


def grant(**extra):
    return dict(operation='add', user_id=2, group_key='openet_ts', reason='Approved limited collaboration', **extra)


def counts(fixture):
    with fixture[2].connect() as connection:
        return tuple(connection.scalar(sa.select(sa.func.count()).select_from(t)) for t in (memberships, events, acceptances))


def decision(fixture, group_key="openet_ts"):
    return evaluate_feature_access(
        VerifiedPrincipal(kind='human', user_id=2), next(f for f in FEATURES if f.id == group_key), 'act',
        FeatureResourceContext(existing_access_allowed=True, backend='wbt',
                               internal_statement_version=INTERNAL_STATEMENT_VERSION), fixture[3],
    )


@pytest.mark.parametrize("group_key", ["openet_ts", "palouse-agriculture", "weppwq", FULL_FEATURE_ACCESS_GROUP])
def test_grant_ack_remove_real_transport_and_admission(access_client, group_key):
    feature_id = "palouse-agriculture" if group_key == FULL_FEATURE_ACCESS_GROUP else group_key
    login(access_client)
    assert access_client[1].get('/admin/feature-access').status_code == 200
    assert not decision(access_client, feature_id).allowed
    payload = {**grant(), 'group_key': group_key}
    response = post(access_client, payload=payload)
    assert response.status_code == 200
    assert response.json['result'] == dict(user_id=2, group_key=group_key, member=True, changed=True)
    assert post(access_client, payload=payload).json['result']['changed'] is False
    assert not decision(access_client, feature_id).allowed
    login(access_client, 2)
    profile = access_client[1].get('/profile')
    assert profile.status_code == 200
    assert 'actions await acknowledgment' in profile.text
    assert 'Approved limited collaboration' not in profile.text
    payload = dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION)
    assert post(access_client, ACK_URL, payload).json['result']['changed'] is True
    assert post(access_client, ACK_URL, payload).json['result']['changed'] is False
    assert decision(access_client, feature_id).allowed
    login(access_client)
    assert post(access_client, payload={**grant(), 'group_key': group_key, 'operation': 'remove'}).json['result']['member'] is False
    assert not decision(access_client, feature_id).allowed
    assert counts(access_client) == (0, 2, 1)
    history = access_client[1].get('/admin/feature-access').text
    assert 'Approved limited collaboration' in history
    assert group_key in history
    if group_key == FULL_FEATURE_ACCESS_GROUP:
        assert "All current and future registered feature groups" in history
        assert "Covers every current and future registered feature group" in profile.text


@pytest.mark.parametrize('patch', [
    {'user_id': True}, {'user_id': '2'}, {'user_id': 999}, {'user_id': -1},
    {'group_key': 'no-such-group'}, {'group_key': []}, {'operation': []},
    {'reason': ''}, {'reason': '   '}, {'reason': None}, {'actor_id': 3},
    {'role': 'Root'}, {'expires_at': '2020-01-01T00:00:00Z'},
    {'expires_at': '2030-01-01'}, {'review_at': '2030-01-01T12:00:00+02:00'},
    {'operation': 'remove', 'expires_at': None},
])
def test_invalid_membership_no_partial_write(access_client, patch):
    login(access_client)
    response = post(access_client, payload={**grant(), **patch})
    assert response.status_code == 400
    assert response.json['error']['code'] == 'validation_error'
    assert counts(access_client) == (0, 0, 0)


@pytest.mark.parametrize('patch,code', [
    ({'user_id': 1}, 400), ({'role': 'Root'}, 400), ({'accepts_training': 'true'}, 400),
    ({'accepts_training': False}, 400), ({'statement_version': 'old'}, 409),
])
def test_acknowledgment_cannot_target_another_account(access_client, patch, code):
    login(access_client, 2)
    response = post(access_client, ACK_URL, dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION) | patch)
    assert response.status_code == code
    assert counts(access_client) == (0, 0, 0)


def test_authentication_authorization_csrf_and_content_type(access_client):
    assert post(access_client, payload=grant()).status_code == 401
    login(access_client, 2)
    assert post(access_client, payload=grant()).status_code == 403
    assert access_client[1].get('/admin/feature-access').status_code == 403
    login(access_client)
    assert post(access_client, payload=grant(), csrf=False).status_code == 400
    assert post(access_client, payload=grant(), content_type='text/plain').status_code == 400
    assert counts(access_client) == (0, 0, 0)


def test_membership_notification_preference_is_private_and_reversible(access_client):
    _, client, _, store = access_client
    endpoint = '/profile/notifications'
    field = 'internal_access_membership_notifications'

    def submit(values, **extra):
        return client.post(endpoint, data={field: values, 'csrf_token': client.get('/test-csrf').text, **extra})

    def enabled(user_id):
        return store.account_status(user_id, INTERNAL_STATEMENT_VERSION)[field]

    def profile_control():
        page = client.get('/profile')
        assert page.status_code == 200
        html = BeautifulSoup(page.data, 'html.parser')
        control = html.select_one(f'input[type="checkbox"][name="{field}"]')
        assert control is not None
        assert control.find_parent('section')['aria-labelledby'] == 'notifications-heading'
        return control

    assert submit(['off']).status_code == 401
    login(access_client, 2)
    assert enabled(2)
    assert profile_control().has_attr('checked')
    assert client.post(endpoint, data={field: 'off'}).status_code == 400
    assert submit(['off'], user_id='3').status_code == 400
    assert submit(['invalid']).status_code == 400
    assert enabled(2)
    saved = submit(['off'])
    assert saved.status_code == 303
    assert saved.location.endswith('/profile#notifications-heading')
    assert enabled(2) is False
    control = profile_control()
    assert not control.has_attr('checked')
    assert 'Notification preference saved.' in control.find_parent('section').get_text()
    assert control.find_parent('body').get_text().count('Notification preference saved.') == 1
    assert enabled(3)
    assert submit(['off', 'on']).status_code == 303
    assert enabled(2)
    assert profile_control().has_attr('checked')


def test_acknowledgment_is_own_and_profile_is_private(access_client):
    login(access_client, 2)
    post(access_client, ACK_URL, dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION))
    with access_client[2].connect() as connection:
        assert connection.execute(sa.select(acceptances.c.user_id)).scalars().all() == [2]
    login(access_client, 3)
    assert 'You have accepted this version.' not in access_client[1].get('/profile').text


def test_poweruser_onboarding_is_atomic_current_user_only_and_idempotent(access_client):
    login(access_client, 2)
    profile = access_client[1].get('/profile')
    assert profile.status_code == 200
    assert 'Do you need PowerUser access?' in profile.text
    payload = {
        'needs_poweruser': True,
        'accepts_training': True,
        'statement_version': POWERUSER_STATEMENT_VERSION,
    }
    first = post(access_client, POWERUSER_URL, payload)
    assert first.status_code == 200
    assert first.json['result'] == {
        'status': 'granted',
        'role_changed': True,
        'statement_version': POWERUSER_STATEMENT_VERSION,
    }
    repeated = post(access_client, POWERUSER_URL, payload)
    assert repeated.status_code == 200
    assert repeated.json['result']['role_changed'] is False
    with access_client[2].connect() as connection:
        role_names = set(connection.execute(sa.select(roles.c.name).select_from(
            roles.join(roles_users, roles.c.id == roles_users.c.role_id)
        ).where(roles_users.c.user_id == 2)).scalars())
        records = connection.execute(sa.select(acceptances).where(
            acceptances.c.user_id == 2,
            acceptances.c.statement_kind == 'poweruser',
        )).mappings().all()
    assert role_names == {'User', 'PowerUser'}
    assert len(records) == 1
    assert records[0].statement_version == POWERUSER_STATEMENT_VERSION
    assert records[0].decision_rule == POWERUSER_DECISION_RULE
    assert records[0].approved_at is not None
    assert 'PowerUser access is active.' in access_client[1].get('/profile').text


@pytest.mark.parametrize('patch,code', [
    ({'needs_poweruser': False}, 400),
    ({'needs_poweruser': 'true'}, 400),
    ({'accepts_training': False}, 400),
    ({'accepts_training': 'true'}, 400),
    ({'statement_version': None}, 400),
    ({'statement_version': 'old'}, 409),
    ({'user_id': 3}, 400),
    ({'role': 'Root'}, 400),
    ({'decision_rule': 'manual'}, 400),
])
def test_invalid_poweruser_onboarding_cannot_grant(access_client, patch, code):
    login(access_client, 2)
    payload = {
        'needs_poweruser': True,
        'accepts_training': True,
        'statement_version': POWERUSER_STATEMENT_VERSION,
    }
    response = post(access_client, POWERUSER_URL, payload | patch)
    assert response.status_code == code
    with access_client[2].connect() as connection:
        has_poweruser = connection.execute(sa.select(roles_users.c.user_id).select_from(
            roles_users.join(roles, roles_users.c.role_id == roles.c.id)
        ).where(roles_users.c.user_id == 2, roles.c.name == 'PowerUser')).first()
        poweruser_acceptances = connection.scalar(sa.select(sa.func.count()).select_from(
            acceptances
        ).where(acceptances.c.statement_kind == 'poweruser'))
    assert has_poweruser is None
    assert poweruser_acceptances == 0


def test_poweruser_onboarding_requires_every_server_owned_field(access_client):
    login(access_client, 2)
    complete = {
        'needs_poweruser': True,
        'accepts_training': True,
        'statement_version': POWERUSER_STATEMENT_VERSION,
    }
    for missing in complete:
        response = post(
            access_client,
            POWERUSER_URL,
            {key: value for key, value in complete.items() if key != missing},
        )
        assert response.status_code == 400
    with access_client[2].connect() as connection:
        assert connection.execute(sa.select(roles_users.c.user_id).select_from(
            roles_users.join(roles, roles_users.c.role_id == roles.c.id)
        ).where(roles_users.c.user_id == 2, roles.c.name == 'PowerUser')).first() is None


def test_legacy_poweruser_is_preserved_without_fabricated_acceptance(access_client):
    with access_client[2].begin() as connection:
        role_id = connection.scalar(sa.select(roles.c.id).where(roles.c.name == 'PowerUser'))
        connection.execute(roles_users.insert().values(user_id=2, role_id=role_id))
    login(access_client, 2)
    profile = access_client[1].get('/profile')
    assert profile.status_code == 200
    assert 'PowerUser access is active.' in profile.text
    assert 'No action is required' in profile.text
    with access_client[2].connect() as connection:
        assert connection.scalar(sa.select(sa.func.count()).select_from(acceptances)) == 0


def test_missing_poweruser_role_is_unavailable_without_partial_acceptance(access_client):
    with access_client[2].begin() as connection:
        connection.execute(roles.delete().where(roles.c.name == 'PowerUser'))
    login(access_client, 2)
    response = post(access_client, POWERUSER_URL, {
        'needs_poweruser': True,
        'accepts_training': True,
        'statement_version': POWERUSER_STATEMENT_VERSION,
    })
    assert response.status_code == 503
    assert response.json['error']['code'] == 'feature_access_unavailable'
    with access_client[2].connect() as connection:
        assert connection.scalar(sa.select(sa.func.count()).select_from(acceptances)) == 0


def test_database_failure_is_correlated_and_rolls_back(access_client, caplog):
    login(access_client)
    with access_client[2].begin() as connection:
        connection.execute(sa.text("ALTER TABLE feature_access_event ADD CONSTRAINT reject_test_event CHECK (reason = 'never')"))
    response = post(access_client, payload=grant())
    assert response.status_code == 503
    assert response.json['error_id'] in caplog.text
    assert 'CHECK' not in response.text and 'Traceback' not in response.text
    assert counts(access_client) == (0, 0, 0)


@pytest.mark.parametrize("user_id,allowed", [(1, True), (2, False), (4, False), (5, True)])
def test_membership_editor_role_matrix(access_client, user_id, allowed):
    login(access_client, user_id)
    client = access_client[1]
    profile = client.get("/profile")
    assert profile.status_code == 200
    assert 'data-internal-access' in profile.text
    assert 'href="/admin/feature-access"' not in profile.text
    page = client.get("/admin/feature-access")
    assert page.status_code == (200 if allowed else 403)
    if allowed:
        assert ('href="/usermod"' in page.text) == (user_id == 5)
    for operation in ["add", "remove"]:
        response = post(access_client, payload={**grant(), "operation": operation})
        assert response.status_code == (200 if allowed else 403)
    assert counts(access_client) == (0, 2 if allowed else 0, 0)


def test_root_alone_cannot_write_at_database_boundary(access_client):
    with pytest.raises(PermissionError, match="Admin"):
        access_client[3].change_membership(actor_id=4, features=FEATURES, **grant())
    assert counts(access_client) == (0, 0, 0)


def test_dates_conflict_and_expired_profile(access_client):
    login(access_client)
    payload = grant(review_at='2025-01-01T00:00:00Z', expires_at='2099-01-01T00:00:00Z')
    assert post(access_client, payload=payload).status_code == 200
    assert post(access_client, payload=grant()).status_code == 409
    with access_client[2].begin() as connection:
        connection.execute(memberships.update().values(expires_at=sa.text("now() - interval '1 day'")))
    login(access_client, 2)
    assert 'membership expired' in access_client[1].get('/profile').text


def test_initialization_cli_audits_and_is_idempotent(access_client):
    runner = access_client[0].test_cli_runner()
    args = ['admin', 'initialize-feature-access', '--email', 'rogerlew@gmail.com', '--reason', 'API and compute limits; continuing maintainer access']
    @access_client[0].context_processor
    def request_context():
        return {"render_path": request.path}

    with access_client[0].extensions["mail"].record_messages() as mail:
        result = runner.invoke(args=args)
        assert result.exit_code == 0, result.output
        assert counts(access_client) == (2, 2, 0)
        assert runner.invoke(args=args).exit_code == 0
    assert [msg.recipients for msg in mail] == [["rogerlew@gmail.com"], ["rogerlew@gmail.com"]]
    assert counts(access_client) == (2, 2, 0)
    with access_client[2].connect() as connection:
        assert set(connection.execute(sa.select(memberships.c.user_id)).scalars()) == {1}
        assert set(connection.execute(sa.select(events.c.actor_id)).scalars()) == {1}


def test_initializer_conflict_has_no_partial_grant(access_client):
    login(access_client)
    assert post(access_client, payload=grant()).status_code == 200
    with pytest.raises(ValueError, match='sole maintainer'):
        access_client[3].initialize_maintainer(1, features=FEATURES, reason='initial setup')
    assert counts(access_client) == (1, 1, 0)


@pytest.mark.parametrize('session_kind', ['none', 'stale', 'inactive'])
@pytest.mark.parametrize('url', [ADMIN_URL, ACK_URL])
def test_token_cannot_substitute_for_browser_session(access_client, session_kind, url):
    app, client, engine, _store = access_client
    with app.app_context():
        datastore = app.extensions['security'].datastore
        token = datastore.find_user(id=1).get_auth_token()
        inactive = datastore.find_user(id=3)
        inactive.active = False
        inactive_id = inactive.fs_uniquifier
        datastore.commit()
    csrf = client.get('/test-csrf').text
    with client.session_transaction() as cookie_session:
        if session_kind != 'none':
            cookie_session['_user_id'] = inactive_id if session_kind == 'inactive' else 'deleted-account'
    payload = grant() if url == ADMIN_URL else dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION)
    response = client.post(url, json=payload, headers={'X-CSRFToken': csrf, 'Authentication-Token': token})
    assert response.status_code == 401
    assert response.json['error']['code'] == 'unauthorized'
    assert counts(access_client) == (0, 0, 0)


def test_inactive_account_can_be_pregranted_but_is_not_effective(access_client):
    login(access_client)
    with access_client[2].begin() as connection:
        connection.execute(sa.text('UPDATE "user" SET active = false WHERE id = 2'))
    response = post(access_client, payload=grant())
    assert response.status_code == 200
    assert response.json['result'] == dict(user_id=2, group_key='openet_ts', changed=True, member=False)
    assert access_client[3].membership(2, 'openet_ts') == (False, False)
    assert 'Inactive account' in access_client[1].get('/admin/feature-access').text


def test_initializer_second_event_failure_rolls_back_both_groups(access_client):
    with access_client[2].begin() as connection:
        connection.execute(sa.text("ALTER TABLE feature_access_event ADD CONSTRAINT reject_second_event CHECK (group_key <> 'openet_ts')"))
    with pytest.raises(sa.exc.IntegrityError):
        access_client[3].initialize_maintainer(1, features=FEATURES, reason='initial setup')
    assert counts(access_client) == (0, 0, 0)


def test_internal_receipts_through_inbox_and_transactional_mail(access_client):
    app, _client, engine, _store = access_client
    reason = 'Field study <pilot>\nApproved for spring.'
    ack = dict(accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION)
    login(access_client)
    with app.extensions["mail"].record_messages() as messages:
        payload = {**grant(), "group_key": "palouse-agriculture", "reason": reason}
        assert post(access_client, payload=payload).json["result"]["changed"]
        assert not post(access_client, payload=payload).json["result"]["changed"]
        login(access_client, 2)
        assert post(access_client, ACK_URL, ack).json["result"]["changed"]
        assert not post(access_client, ACK_URL, ack).json["result"]["changed"]
        login(access_client)
        removal = {**payload, "operation": "remove", "reason": "Study finished."}
        assert post(access_client, payload=removal).json["result"]["changed"]
        assert not post(access_client, payload=removal).json["result"]["changed"]
    with engine.connect() as conn:
        rows = conn.execute(sa.select(notifications.c.kind, notifications.c.title, notifications.c.body,
                                      recipients.c.user_id).select_from(
            notifications.join(recipients)).order_by(notifications.c.id)).all()
    assert [row.kind for row in rows] == ["internal_membership_add", "internal_statement_accepted",
                                          "internal_membership_remove"]
    assert [message.subject for message in messages] == [row.title for row in rows]
    for row, message in zip(rows, messages, strict=True):
        assert row.user_id == 2 and message.recipients == ["user2@example.test"]
        assert "https://accounts.example.test/weppcloud/profile#internal-access-heading" in message.body
        assert "localhost" not in message.html
    assert reason in rows[0].body and reason in messages[0].body
    assert "Palouse Agriculture" in rows[0].body and "accept the current statement" in messages[0].body
    assert "&lt;pilot&gt;" in messages[0].html and "<pilot>" not in messages[0].html
    assert INTERNAL_STATEMENT_VERSION in rows[1].body and INTERNAL_STATEMENT_VERSION in messages[1].body
    assert "Study finished." in rows[2].body and "Study finished." in messages[2].body


def test_opt_out_suppresses_both_membership_channels_only(access_client):
    app, _client, engine, store = access_client
    store.set_membership_notifications(2, False)
    login(access_client)
    with app.extensions["mail"].record_messages() as messages:
        assert post(access_client, payload=grant()).json["result"]["changed"]
        login(access_client, 2)
        assert post(access_client, ACK_URL, dict(
            accepts_training=True, statement_version=INTERNAL_STATEMENT_VERSION)).json["result"]["changed"]
        login(access_client)
        assert post(access_client, payload={**grant(), "operation": "remove"}).json["result"]["changed"]
        store.set_membership_notifications(2, True)
        assert post(access_client, payload=grant()).json["result"]["changed"]
    with engine.connect() as conn:
        rows = conn.execute(sa.select(notifications.c.kind).order_by(notifications.c.id)).scalars().all()
    assert rows == ["internal_statement_accepted", "internal_membership_add"]
    assert [msg.subject for msg in messages] == ["Internal access statement accepted", "Internal group membership added"]
    assert counts(access_client) == (1, 3, 1)


@pytest.mark.parametrize("kind,state,address,verified,expected", [
    ("cilogon", "none", None, None, None),
    ("cilogon", "none", "contact@example.test", "old@example.test", None),
    ("cilogon", "none", "contact@example.test", "contact@example.test", "contact@example.test"),
    ("shared", "pending", "user2@example.test", None, None),
    ("shared", "none", "user2@example.test", None, "user2@example.test"),
])
def test_notice_uses_only_eligible_account_mailbox(access_client, kind, state, address, verified, expected):
    from datetime import datetime, timezone

    app, _client, engine, _store = access_client
    with app.app_context():
        ds = app.extensions["security"].datastore
        user = ds.find_user(id=2)
        user.account_kind, user.local_credential_state = kind, state
        user.email = None if kind == "cilogon" else address
        user.contact_email = address if kind == "cilogon" else None
        user.mailbox_verified_email = verified
        user.mailbox_verified_at = datetime.now(timezone.utc) if verified else None
        ds.commit()
    login(access_client)
    with app.extensions["mail"].record_messages() as messages:
        assert post(access_client, payload=grant()).json["result"]["changed"]
    assert [msg.recipients for msg in messages] == ([[expected]] if expected else [])
    with engine.connect() as conn:
        assert conn.scalars(sa.select(recipients.c.user_id)).all() == [2]


def test_delivery_failure_keeps_grant_and_inbox_and_replay_does_not_resend(access_client, monkeypatch, caplog):
    from smtplib import SMTPException
    from wepppy.weppcloud.utils import feature_access_web

    failures = []
    def fail_delivery(*args, **kwargs):
        failures.append(args[0])
        raise SMTPException("private SMTP detail")

    monkeypatch.setattr(feature_access_web, "send_mail", fail_delivery)
    login(access_client)
    assert post(access_client, payload=grant()).json["result"]["changed"]
    assert not post(access_client, payload=grant()).json["result"]["changed"]
    assert failures == ["Internal group membership added"]
    assert counts(access_client) == (1, 1, 0)
    with access_client[2].connect() as conn:
        assert conn.scalars(sa.select(recipients.c.user_id)).all() == [2]
    assert "email failed event=feature_access_event:" in caplog.text
    assert "private SMTP detail" not in caplog.text


def test_inbox_failure_rolls_back_decision_before_sending_mail(access_client, caplog):
    app, _client, engine, _store = access_client
    with engine.begin() as conn:
        conn.execute(sa.text("ALTER TABLE notification ADD CHECK (kind <> 'internal_membership_add')"))
    login(access_client)
    with app.extensions["mail"].record_messages() as messages:
        payload = {**grant(), "reason": "Private reason marker for rollback."}
        assert post(access_client, payload=payload).status_code == 503
    assert payload["reason"] not in caplog.text
    assert not messages and counts(access_client) == (0, 0, 0)
    with engine.connect() as conn:
        assert conn.scalars(sa.select(notifications.c.id)).all() == []
