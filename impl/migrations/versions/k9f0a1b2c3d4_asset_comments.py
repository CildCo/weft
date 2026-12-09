"""asset comments

Revision ID: k9f0a1b2c3d4
Revises: j8e9f0a1b2c3
"""
import sqlalchemy as sa
from alembic import op

revision = "k9f0a1b2c3d4"
down_revision = "j8e9f0a1b2c3"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "asset_comment",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(),
                  sa.ForeignKey("project.id"), nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("asset.id"),
                  nullable=False),
        sa.Column("actor", sa.String(length=64), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False,
                  server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_by", sa.String(length=64)),
    )
    op.create_index("ix_asset_comment_asset_created", "asset_comment",
                    ["asset_id", "created_at"])
    op.create_index("ix_asset_comment_project_id", "asset_comment",
                    ["project_id"])


def downgrade():
    op.drop_index("ix_asset_comment_project_id", table_name="asset_comment")
    op.drop_index("ix_asset_comment_asset_created", table_name="asset_comment")
    op.drop_table("asset_comment")
