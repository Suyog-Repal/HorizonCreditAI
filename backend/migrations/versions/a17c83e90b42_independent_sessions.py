"""Give each workspace login an independent session."""
from alembic import op
import sqlalchemy as sa

revision = "a17c83e90b42"
down_revision = "6c6e0bea60ec"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("user_sessions")
