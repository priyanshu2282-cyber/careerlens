"""Durable AI reservations and job freshness index."""
import sqlalchemy as sa
from alembic import op

revision = "72bc4a109ef1"
down_revision = "0e8416c43227"
branch_labels = depends_on = None


def upgrade():
    op.create_table("ai_usage", sa.Column("day", sa.Date, primary_key=True),
                    sa.Column("actor", sa.String(48), primary_key=True),
                    sa.Column("units", sa.BigInteger, nullable=False))
    op.create_index("ix_jobs_active_verified", "jobs", ["is_active", "last_verified_at"])


def downgrade():
    op.drop_index("ix_jobs_active_verified", table_name="jobs")
    op.drop_table("ai_usage")
