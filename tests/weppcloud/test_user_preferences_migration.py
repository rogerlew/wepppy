from __future__ import annotations

import importlib

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

pytestmark = pytest.mark.unit


def test_user_preferences_merge_migration_upgrade_downgrade_upgrade() -> None:
    migration = importlib.import_module(
        "wepppy.weppcloud.migrations.versions."
        "c91f6b2a4d7e_add_user_preferences"
    )
    assert migration.down_revision == ("7b3c068e7a1d", "b7d9c3e2f1a4")

    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        context = MigrationContext.configure(connection)
        with Operations.context(context):
            migration.upgrade()
        inspector = sa.inspect(connection)
        assert "user_preferences" in inspector.get_table_names()
        assert inspector.get_pk_constraint("user_preferences")["name"] == (
            "pk_user_preferences"
        )
        assert {
            item["name"] for item in inspector.get_check_constraints("user_preferences")
        } == {
            "ck_user_preferences_unit_system",
            "ck_user_preferences_wbt_boundary_touch_behavior",
        }

        with Operations.context(context):
            migration.downgrade()
        assert "user_preferences" not in sa.inspect(connection).get_table_names()

        with Operations.context(context):
            migration.upgrade()
        assert "user_preferences" in sa.inspect(connection).get_table_names()


def test_internal_membership_notification_migration_preserves_preferences():
    """Exercise legacy data and independent saves against the actual migration."""
    from wepppy.weppcloud.utils.feature_access_store import FeatureAccessStore, membership_notifications_enabled

    legacy = importlib.import_module("wepppy.weppcloud.migrations.versions.c91f6b2a4d7e_add_user_preferences")
    migration = importlib.import_module("wepppy.weppcloud.migrations.versions.c6bc707d4e32_internal_access_notifications")
    engine = sa.create_engine("sqlite://")
    store = FeatureAccessStore(engine)
    with engine.begin() as connection:
        connection.execute(sa.text('CREATE TABLE "user" (id INTEGER PRIMARY KEY, active BOOLEAN NOT NULL)'))
        connection.execute(sa.text('INSERT INTO "user" VALUES (1, TRUE), (2, TRUE)'))
        with Operations.context(MigrationContext.configure(connection)):
            legacy.upgrade()
            connection.execute(sa.text("INSERT INTO user_preferences (user_id, unit_system) VALUES (1, 'english')"))
            migration.upgrade()
        assert membership_notifications_enabled(connection, 1)
        assert membership_notifications_enabled(connection, 2)
    store.set_membership_notifications(1, False)
    store.set_membership_notifications(2, False)
    with engine.begin() as connection:
        assert not membership_notifications_enabled(connection, 1)
        assert not membership_notifications_enabled(connection, 2)
        assert connection.execute(sa.text("SELECT unit_system FROM user_preferences ORDER BY user_id")).scalars().all() == [
            "english", "config",
        ]
        connection.execute(sa.text("UPDATE user_preferences SET unit_system='si' WHERE user_id=1"))
        assert not membership_notifications_enabled(connection, 1)
        with Operations.context(MigrationContext.configure(connection)):
            migration.downgrade()
            assert "internal_access_membership_notifications" not in {
                col["name"] for col in sa.inspect(connection).get_columns("user_preferences")
            }
            migration.upgrade()
        assert membership_notifications_enabled(connection, 1)
        assert connection.scalar(sa.text("SELECT unit_system FROM user_preferences WHERE user_id=1")) == "si"
