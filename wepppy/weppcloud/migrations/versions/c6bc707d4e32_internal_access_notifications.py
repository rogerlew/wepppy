"""Add the account preference for internal group membership notices."""

from alembic import op
import sqlalchemy as sa

revision = "c6bc707d4e32"
down_revision = "8bf54a19e326"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_preferences", sa.Column(
        "internal_access_membership_notifications", sa.Boolean(), nullable=False, server_default=sa.true(),
    ))


def downgrade():
    op.drop_column("user_preferences", "internal_access_membership_notifications")
