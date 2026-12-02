"""Register the Roads beta group without assigning users."""

from alembic import op
import sqlalchemy as sa

revision = "da623d10b780"
down_revision = "a7c1106e42b9"
branch_labels = None
depends_on = None


def upgrade():
    groups = sa.table("feature_access_group", sa.column("key", sa.String),
                      sa.column("label", sa.String), sa.column("active", sa.Boolean))
    op.bulk_insert(groups, [{"key": "roads", "label": "Roads beta", "active": True}])


def downgrade():
    raise RuntimeError("Retain Roads beta membership and audit history when rolling back consumers")
