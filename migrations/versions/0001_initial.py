"""Initial application table and lookup indexes."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company", sa.String(120), nullable=False),
        sa.Column("role", sa.String(160), nullable=False),
        sa.Column("company_key", sa.String(360), nullable=False),
        sa.Column("role_key", sa.String(480), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("source_url", sa.String(2083), nullable=True),
        sa.Column("applied_date", sa.Date(), nullable=True),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("follow_up_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("created_date", sa.Date(), nullable=False),
        sa.UniqueConstraint("company_key", "role_key", name="uq_application_company_role"))
    op.create_index("ix_app_status_archived", "applications", ["status", "archived"])
    op.create_index("ix_app_followup", "applications", ["follow_up_date"])


def downgrade():
    op.drop_index("ix_app_followup", table_name="applications")
    op.drop_index("ix_app_status_archived", table_name="applications")
    op.drop_table("applications")
