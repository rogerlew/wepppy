"""Register Palouse Agriculture and standalone WEPP-WQ without assigning users."""

from alembic import op
import sqlalchemy as sa

revision = "b730d48ae926"
down_revision = "da623d10b780"
branch_labels = None
depends_on = None


def upgrade():
    groups = sa.table("feature_access_group", sa.column("key", sa.String),
                      sa.column("label", sa.String), sa.column("active", sa.Boolean))
    op.bulk_insert(groups, [
        {"key": "palouse-agriculture", "label": "Palouse Agriculture", "active": True},
        {"key": "weppwq", "label": "WEPP-WQ", "active": True},
    ])


def downgrade():
    raise RuntimeError("Retain Internal group membership and audit history when rolling back consumers")
