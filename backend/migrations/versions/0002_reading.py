"""reading: passages, reading_sessions

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "passages",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("language", sa.String(8), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("word_count", sa.Integer, nullable=False),
        sa.Column("letter_count", sa.Integer, nullable=True),
        sa.Column("source_title", sa.String(300), nullable=False),
        sa.Column("source_author", sa.String(200), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("license", sa.String(500), nullable=False),
        sa.Column("review_status", sa.String(16), nullable=False),
    )
    op.create_index("ix_passages_language", "passages", ["language"])

    op.create_table(
        "reading_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("passage_id", sa.String(64), sa.ForeignKey("passages.id"), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active_ms", sa.Integer, nullable=True),
        sa.Column("words_read", sa.Integer, nullable=True),
        sa.Column("wpm", sa.Float, nullable=True),
    )
    op.create_index("ix_reading_sessions_user_id", "reading_sessions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_reading_sessions_user_id", table_name="reading_sessions")
    op.drop_table("reading_sessions")
    op.drop_index("ix_passages_language", table_name="passages")
    op.drop_table("passages")
