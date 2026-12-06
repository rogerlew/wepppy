"""Register the account grant for current and future feature groups."""

from alembic import op
import sqlalchemy as sa

revision = "8bf54a19e326"
down_revision = "b730d48ae926"
branch_labels = None
depends_on = None


def upgrade():
    groups = sa.table("feature_access_group", sa.column("key", sa.String),
                      sa.column("label", sa.String), sa.column("active", sa.Boolean))
    op.bulk_insert(groups, [
        {"key": "full-feature-access", "label": "Full feature access", "active": True},
    ])


def downgrade():
    raise RuntimeError("Retain the full feature access grant and its audit history when rolling back consumers")
