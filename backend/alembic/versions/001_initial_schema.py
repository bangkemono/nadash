"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-18
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")

    op.create_table(
        "admins",
        sa.Column("id", postgresql.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("username", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), server_default=sa.text("'admin'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )

    op.create_table(
        "sites",
        sa.Column("id", postgresql.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("target_ip", sa.Text(), nullable=False),
        sa.Column("agent_api_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_api_key"),
    )

    op.create_table(
        "waf_logs",
        sa.Column("id", postgresql.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("site_id", postgresql.UUID(), nullable=False),
        sa.Column("time", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("src_ip", sa.Text(), nullable=False),
        sa.Column("dst_ip", sa.Text(), nullable=True),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column("uri", sa.Text(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("req_length", sa.Integer(), nullable=True),
        sa.Column("location", sa.Text(), nullable=True),
        sa.Column("rate_limited", sa.Boolean(), server_default=sa.text("FALSE"), nullable=True),
        sa.PrimaryKeyConstraint("id", "time"),
        sa.ForeignKeyConstraint(["site_id"], ["sites.id"], ondelete="CASCADE"),
    )
    op.execute("SELECT create_hypertable('waf_logs', 'time', if_not_exists => TRUE)")

    op.create_table(
        "history",
        sa.Column("id", postgresql.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("site_id", postgresql.UUID(), nullable=False),
        sa.Column("time", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("cpu", sa.Float(), nullable=False),
        sa.Column("ram", sa.Float(), nullable=False),
        sa.Column("mbps", sa.Float(), nullable=False),
        sa.Column("pps", sa.BigInteger(), server_default=sa.text("0"), nullable=True),
        sa.PrimaryKeyConstraint("id", "time"),
        sa.ForeignKeyConstraint(["site_id"], ["sites.id"], ondelete="CASCADE"),
    )
    op.execute("SELECT create_hypertable('history', 'time', if_not_exists => TRUE)")

    op.create_index("idx_waf_logs_time", "waf_logs", [sa.text("time DESC")])
    op.create_index("idx_waf_logs_action", "waf_logs", ["action"])
    op.create_index("idx_waf_logs_site_id", "waf_logs", ["site_id"])
    op.create_index("idx_waf_logs_src_ip", "waf_logs", ["src_ip"])
    op.create_index("idx_waf_logs_time_action", "waf_logs", [sa.text("time DESC"), "action"])
    op.create_index("idx_history_time", "history", [sa.text("time DESC")])


def downgrade() -> None:
    op.drop_table("history")
    op.drop_table("waf_logs")
    op.drop_table("sites")
    op.drop_table("admins")
