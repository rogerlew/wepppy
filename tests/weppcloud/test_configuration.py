from __future__ import annotations

from datetime import timedelta

import pytest

import wepppy.weppcloud.configuration as configuration
from wepppy.config import redis_settings

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def isolated_support_environment(monkeypatch):
    monkeypatch.delenv("WEPPCLOUD_DEPLOYMENT_PROFILE", raising=False)
    monkeypatch.delenv("TEST_SUPPORT_ENABLED", raising=False)


class _DummyApp:
    def __init__(self) -> None:
        self.config = {}


def _build_configured_app(
    monkeypatch: pytest.MonkeyPatch,
    *,
    zoho_email: str | None = None,
    zoho_password: str | None = None,
) -> _DummyApp:
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("SECURITY_PASSWORD_SALT", "test-salt")
    monkeypatch.setattr(configuration, "_build_session_redis", lambda: "redis-client")

    if zoho_email is None:
        monkeypatch.delenv("ZOHO_NOREPLY_EMAIL", raising=False)
    else:
        monkeypatch.setenv("ZOHO_NOREPLY_EMAIL", zoho_email)

    if zoho_password is None:
        monkeypatch.delenv("ZOHO_NOREPLY_EMAIL_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("ZOHO_NOREPLY_EMAIL_PASSWORD", zoho_password)

    app = _DummyApp()
    configuration.config_app(app)
    return app


def test_build_session_redis_uses_native_session_kwargs(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_session_kwargs(db_default: int = 11) -> dict:
        captured["db_default"] = db_default
        return {"host": "session-cache", "port": 6380, "db": 11}

    def fake_redis(**kwargs):
        captured["kwargs"] = kwargs
        return "client"

    monkeypatch.setattr(redis_settings, "session_redis_connection_kwargs", fake_session_kwargs)
    monkeypatch.setattr(configuration.redis, "Redis", fake_redis)

    result = configuration._build_session_redis()

    assert result == "client"
    assert captured["db_default"] == 11
    assert captured["kwargs"] == {"host": "session-cache", "port": 6380, "db": 11}


def test_config_app_uses_uidaho_mail_defaults_when_zoho_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SESSION_COOKIE_SAMESITE", raising=False)
    monkeypatch.delenv("SESSION_COOKIE_NAME", raising=False)
    monkeypatch.delenv("SESSION_COOKIE_PRIMARY_NAME", raising=False)
    monkeypatch.delenv("SESSION_COOKIE_LEGACY_NAME", raising=False)
    monkeypatch.delenv("SESSION_COOKIE_MIGRATION_ENABLED", raising=False)
    app = _build_configured_app(monkeypatch)

    assert app.config["MAIL_SERVER"] == "mx.uidaho.edu"
    assert app.config["MAIL_PORT"] == 25
    assert app.config["MAIL_USE_TLS"] is False
    assert app.config["MAIL_USE_SSL"] is False
    assert app.config["MAIL_USERNAME"] == "noreply@uidaho.edu"
    assert "MAIL_PASSWORD" not in app.config
    assert app.config["SECURITY_EMAIL_SENDER"] == "cals-wepp@uidaho.edu"
    assert app.config["EMAIL_SUBJECT_REGISTER"] == "Welcome to WEPPcloud"
    assert app.config["EMAIL_SUBJECT_CONFIRM"] == "Confirm your WEPPcloud email"
    assert app.config["EMAIL_SUBJECT_PASSWORD_RESET"] == "Reset your WEPPcloud password"
    assert app.config["EMAIL_SUBJECT_PASSWORD_NOTICE"] == "Your WEPPcloud password was reset"
    assert (
        app.config["EMAIL_SUBJECT_PASSWORD_CHANGE_NOTICE"]
        == "Your WEPPcloud password was changed"
    )
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["SESSION_COOKIE_NAME"] == "session"
    assert app.config["SESSION_COOKIE_PRIMARY_NAME"] == "session"
    assert app.config["SESSION_COOKIE_LEGACY_NAME"] == "session"
    assert app.config["SESSION_COOKIE_MIGRATION_ENABLED"] is False
    assert app.config["SESSION_REFRESH_EACH_REQUEST"] is True
    assert app.config["REMEMBER_COOKIE_DURATION"] == timedelta(days=90)
    assert app.config["REMEMBER_COOKIE_SECURE"] is True
    assert app.config["REMEMBER_COOKIE_HTTPONLY"] is True
    assert app.config["REMEMBER_COOKIE_SAMESITE"] == "Lax"
    assert app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] is False


def test_config_app_accepts_secure_host_cookie_migration_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SESSION_COOKIE_NAME", "__Host-weppcloud_session")
    monkeypatch.setenv("SESSION_COOKIE_LEGACY_NAME", "session")
    monkeypatch.setenv("SESSION_COOKIE_MIGRATION_ENABLED", "true")

    app = _build_configured_app(monkeypatch)

    assert app.config["SESSION_COOKIE_NAME"] == "__Host-weppcloud_session"
    assert app.config["SESSION_COOKIE_PRIMARY_NAME"] == "__Host-weppcloud_session"
    assert app.config["SESSION_COOKIE_PATH"] == "/"
    assert app.config["SESSION_COOKIE_DOMAIN"] is None
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_MIGRATION_ENABLED"] is True


def test_config_app_supports_reader_first_legacy_writer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SESSION_COOKIE_NAME", "session")
    monkeypatch.setenv("SESSION_COOKIE_PRIMARY_NAME", "__Host-weppcloud_session")
    monkeypatch.setenv("SESSION_COOKIE_LEGACY_NAME", "session")
    monkeypatch.setenv("SESSION_COOKIE_MIGRATION_ENABLED", "true")

    app = _build_configured_app(monkeypatch)

    assert app.config["SESSION_COOKIE_NAME"] == "session"
    assert app.config["SESSION_COOKIE_PRIMARY_NAME"] == "__Host-weppcloud_session"
    assert app.config["SESSION_COOKIE_LEGACY_NAME"] == "session"


@pytest.mark.parametrize(
    ("env_name", "env_value"),
    [("SESSION_COOKIE_PATH", "/weppcloud"), ("SESSION_COOKIE_DOMAIN", ".wepp.cloud")],
)
def test_config_app_rejects_invalid_secure_host_cookie_profile(
    monkeypatch: pytest.MonkeyPatch,
    env_name: str,
    env_value: str,
) -> None:
    monkeypatch.setenv("SESSION_COOKIE_NAME", "__Host-weppcloud_session")
    monkeypatch.setenv(env_name, env_value)

    with pytest.raises(ValueError, match="__Host-"):
        _build_configured_app(monkeypatch)


@pytest.mark.parametrize("site_prefix", ["/weppcloud", "/alternate-mount"])
def test_config_app_keeps_security_routes_unprefixed_behind_proxy(
    monkeypatch: pytest.MonkeyPatch, site_prefix: str
) -> None:
    monkeypatch.setenv("SITE_PREFIX", site_prefix)

    app = _build_configured_app(monkeypatch)

    assert app.config["APPLICATION_ROOT"] == site_prefix
    assert app.config["SITE_PREFIX"] == site_prefix
    assert app.config["SECURITY_URL_PREFIX"] == ""


def test_config_app_uses_uidaho_mail_defaults_when_zoho_password_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _build_configured_app(monkeypatch, zoho_email="noreply@wepp.cloud")

    assert app.config["MAIL_SERVER"] == "mx.uidaho.edu"
    assert app.config["MAIL_USERNAME"] == "noreply@uidaho.edu"
    assert "MAIL_PASSWORD" not in app.config
    assert app.config["SECURITY_EMAIL_SENDER"] == "cals-wepp@uidaho.edu"


def test_config_app_enables_zoho_mail_when_credentials_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _build_configured_app(
        monkeypatch,
        zoho_email="noreply@wepp.cloud",
        zoho_password="zoho-app-password",
    )

    assert app.config["MAIL_SERVER"] == "smtp.zoho.com"
    assert app.config["MAIL_PORT"] == 587
    assert app.config["MAIL_USE_TLS"] is True
    assert app.config["MAIL_USE_SSL"] is False
    assert app.config["MAIL_USERNAME"] == "noreply@wepp.cloud"
    assert app.config["MAIL_PASSWORD"] == "zoho-app-password"
    assert app.config["SECURITY_EMAIL_SENDER"] == "noreply@wepp.cloud"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, False),
        ("true", True),
        ("1", True),
        ("off", False),
        ("0", False),
    ],
)
def test_config_app_sets_gl_dashboard_batch_enabled_from_env(
    monkeypatch: pytest.MonkeyPatch, raw: str | None, expected: bool
) -> None:
    if raw is None:
        monkeypatch.delenv("GL_DASHBOARD_BATCH_ENABLED", raising=False)
    else:
        monkeypatch.setenv("GL_DASHBOARD_BATCH_ENABLED", raw)

    app = _build_configured_app(monkeypatch)

    assert app.config["GL_DASHBOARD_BATCH_ENABLED"] is expected


def test_config_app_allows_session_cookie_samesite_env_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SESSION_COOKIE_SAMESITE", "Strict")
    app = _build_configured_app(monkeypatch)
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Strict"


def test_config_app_reads_required_secrets_from_file_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    secret_key_path = tmp_path / "secret_key"
    secret_key_path.write_text("file-secret\n", encoding="utf-8")
    salt_path = tmp_path / "security_password_salt"
    salt_path.write_text("file-salt\n", encoding="utf-8")

    monkeypatch.setenv("SECRET_KEY_FILE", str(secret_key_path))
    monkeypatch.setenv("SECURITY_PASSWORD_SALT_FILE", str(salt_path))
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("SECURITY_PASSWORD_SALT", raising=False)
    monkeypatch.setattr(configuration, "_build_session_redis", lambda: "redis-client")

    app = _DummyApp()
    configuration.config_app(app)

    assert app.config["SECRET_KEY"] == "file-secret"
    assert app.config["SECURITY_PASSWORD_SALT"] == b"file-salt"


def test_config_app_builds_database_uri_from_postgres_password_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    password_path = tmp_path / "postgres_password"
    password_path.write_text("p@ss\n", encoding="utf-8")

    monkeypatch.setenv("POSTGRES_PASSWORD_FILE", str(password_path))
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "dbname")
    monkeypatch.setenv("POSTGRES_USER", "user")
    monkeypatch.delenv("SQLALCHEMY_DATABASE_URI", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    app = _build_configured_app(monkeypatch)

    assert app.config["SQLALCHEMY_DATABASE_URI"] == "postgresql://user:p%40ss@db:5433/dbname"


def test_config_app_allows_remember_cookie_env_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REMEMBER_COOKIE_DAYS", "14")
    monkeypatch.setenv("REMEMBER_COOKIE_SAMESITE", "Strict")
    monkeypatch.setenv("REMEMBER_COOKIE_SECURE", "false")
    monkeypatch.setenv("REMEMBER_COOKIE_HTTPONLY", "false")
    monkeypatch.setenv("REMEMBER_COOKIE_REFRESH_EACH_REQUEST", "false")
    monkeypatch.setenv("SESSION_REFRESH_EACH_REQUEST", "false")

    app = _build_configured_app(monkeypatch)

    assert app.config["REMEMBER_COOKIE_DURATION"] == timedelta(days=14)
    assert app.config["REMEMBER_COOKIE_SAMESITE"] == "Strict"
    assert app.config["REMEMBER_COOKIE_SECURE"] is False
    assert app.config["REMEMBER_COOKIE_HTTPONLY"] is False
    assert app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] is False
    assert app.config["SESSION_REFRESH_EACH_REQUEST"] is False


def test_global_remember_refresh_override_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REMEMBER_COOKIE_REFRESH_EACH_REQUEST", "true")
    app = _build_configured_app(monkeypatch)
    assert app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] is False


@pytest.mark.parametrize("raw,expected", [(None, True), ("true", True), (" YES ", True), ("1", True), ("on", True), ("false", False), (" OFF ", False), ("0", False), ("no", False)])
def test_creation_policy_configuration(monkeypatch, raw, expected):
    if raw is None:
        monkeypatch.delenv("WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION", raising=False)
    else:
        monkeypatch.setenv("WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION", raw)
    app = _build_configured_app(monkeypatch)
    assert app.config["WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION"] is expected


@pytest.mark.parametrize("raw", ["", " ", "treu", "disabled", "2"])
def test_creation_policy_rejects_invalid_configuration(monkeypatch, raw):
    monkeypatch.setenv("WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION", raw)
    with pytest.raises(ValueError, match="WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION"):
        _build_configured_app(monkeypatch)


@pytest.mark.parametrize("profile", [None, "", "  ", "production", " Development ", "TEST", "unknown"])
@pytest.mark.parametrize("enabled", [False, True])
def test_support_profile_matrix(monkeypatch, profile, enabled):
    if profile is None:
        monkeypatch.delenv("WEPPCLOUD_DEPLOYMENT_PROFILE", raising=False)
    else:
        monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", profile)
    monkeypatch.setenv("TEST_SUPPORT_ENABLED", str(enabled))
    normalized = (profile or "").strip().lower() or "production"
    if normalized == "unknown" or (normalized == "production" and enabled):
        monkeypatch.setattr(configuration, "_resolve_mail_config", lambda: pytest.fail("guard ran after secret resolution"))
        message = ("WEPPCLOUD_DEPLOYMENT_PROFILE must be production, development, or test"
                   if normalized == "unknown"
                   else "TEST_SUPPORT_ENABLED requires development or test deployment profile")
        with pytest.raises(ValueError, match=f"^{message}$"):
            configuration.config_app(_DummyApp())
    else:
        app = _build_configured_app(monkeypatch)
        assert app.config["WEPPCLOUD_DEPLOYMENT_PROFILE"] == normalized
        assert app.config["TEST_SUPPORT_ENABLED"] is enabled


@pytest.mark.parametrize('compose_name', ['dev', 'prod', 'prod.worker'])
def test_compose_lazy_flask_consumers_share_valid_profile(monkeypatch, compose_name):
    """Support-enabled dev auth imports must work outside the web container too."""
    import importlib.util
    from pathlib import Path
    import yaml
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location('compose_contract', root / 'scripts/compose_deploy_contract.py')
    contract = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(contract)
    source = (root / f'docker/docker-compose.{compose_name}.yml').read_text()
    # Match the hostile/intentional support=true input independently rendered with wctl.
    source = source.replace('${TEST_SUPPORT_ENABLED:-false}', '"true"')
    services = yaml.safe_load(source)['services']
    for name in contract.FLASK_CONSUMERS & services.keys():
        environment = services[name].get('environment', {})
        profile = environment.get('WEPPCLOUD_DEPLOYMENT_PROFILE')
        flag = environment.get('TEST_SUPPORT_ENABLED', 'true')
        if profile is None:
            monkeypatch.delenv('WEPPCLOUD_DEPLOYMENT_PROFILE', raising=False)
        else:
            monkeypatch.setenv('WEPPCLOUD_DEPLOYMENT_PROFILE', profile)
        monkeypatch.setenv('TEST_SUPPORT_ENABLED', flag)
        app = _build_configured_app(monkeypatch)
        assert app.config['WEPPCLOUD_DEPLOYMENT_PROFILE'] == ('development' if compose_name == 'dev' else 'production'), name
        assert app.config['TEST_SUPPORT_ENABLED'] is (compose_name == 'dev'), name


def test_cilogon_optional_config_and_file_secret(monkeypatch,tmp_path):
    from wepppy.config.secrets import SecretConfigurationError
    for key in ('OAUTH_CILOGON_CLIENT_ID','OAUTH_CILOGON_CLIENT_SECRET','OAUTH_CILOGON_CLIENT_SECRET_FILE'):
        monkeypatch.delenv(key,raising=False)
    assert not configuration._load_oauth_providers('https','wepp.cloud','/weppcloud')['cilogon']['enabled']
    secret=tmp_path/'synthetic-secret'
    secret.write_text('synthetic-value\n')
    monkeypatch.setenv('OAUTH_CILOGON_CLIENT_ID','test-client')
    monkeypatch.setenv('OAUTH_CILOGON_CLIENT_SECRET_FILE',str(secret))
    config=configuration._load_oauth_providers('https','wepp.cloud','/weppcloud')['cilogon']
    assert config['enabled'] and config['client_secret']=='synthetic-value'
    assert config['redirect_uri']=='https://wepp.cloud/weppcloud/oauth/cilogon/callback'
    assert config['scope']==['openid','email','profile']
    secret.unlink()
    with pytest.raises(SecretConfigurationError): configuration._load_oauth_providers('https','wepp.cloud','/weppcloud')


def test_profile_recorder_default_and_wepp1_override(monkeypatch):
    monkeypatch.delenv("PROFILE_RECORDER_ENABLED", raising=False)
    assert _build_configured_app(monkeypatch).config["PROFILE_RECORDER_ENABLED"] is True
    monkeypatch.setenv("PROFILE_RECORDER_ENABLED", "false")
    assert _build_configured_app(monkeypatch).config["PROFILE_RECORDER_ENABLED"] is False
