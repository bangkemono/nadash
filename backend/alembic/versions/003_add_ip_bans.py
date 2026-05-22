"""Add ip_bans table for blacklist/whitelist

Revision ID: 003
Revises: 002
Create Date: 2026-05-21
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ip_bans",
        sa.Column("id", postgresql.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("ip", sa.Text(), nullable=False),
        sa.Column("list", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ip"),
        sa.CheckConstraint("list IN ('blacklist', 'whitelist')", name="ck_ip_bans_list"),
    )
    op.create_index("idx_ip_bans_ip", "ip_bans", ["ip"])
    op.create_index("idx_ip_bans_list", "ip_bans", ["list"])


def downgrade() -> None:
    op.drop_table("ip_bans")
