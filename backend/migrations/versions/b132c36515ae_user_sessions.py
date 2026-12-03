"""Account-wide token revocation that accepts existing tokens until rotated."""
import sqlalchemy as sa
from alembic import op
revision = "b132c36515ae"
down_revision = "e8bb21fc23a7"
branch_labels = depends_on = None


def upgrade():
    op.add_column("users", sa.Column("token_version", sa.Integer, server_default="0", nullable=False))
    op.add_column("users", sa.Column("active", sa.Boolean, server_default=sa.true(), nullable=False))


def downgrade():
    op.drop_column("users", "active")
    op.drop_column("users", "token_version")
