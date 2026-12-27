"""ai products: ai_usage, listening_sessions, oral_readings, questions.model and questions.prompt_version

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_usage",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("product", sa.String(16), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("units", sa.Float, nullable=False),
        sa.Column("unit", sa.String(8), nullable=False),
        sa.Column("cost_inr", sa.Float, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_usage_user_id", "ai_usage", ["user_id"])
    op.create_index("ix_ai_usage_created_at", "ai_usage", ["created_at"])

    op.create_table(
        "listening_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("passage_id", sa.String(64), sa.ForeignKey("passages.id"), nullable=False),
        sa.Column("speaker", sa.String(64), nullable=False),
        sa.Column("pace", sa.Float, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("listened_ms", sa.Integer, nullable=True),
    )
    op.create_index("ix_listening_sessions_user_id", "listening_sessions", ["user_id"])

    op.create_table(
        "oral_readings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("passage_id", sa.String(64), sa.ForeignKey("passages.id"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("error", sa.String(64), nullable=True),
        sa.Column("job_id", sa.String(128), nullable=True),
        sa.Column("audio_seconds", sa.Float, nullable=True),
        sa.Column("words_total", sa.Integer, nullable=True),
        sa.Column("words_matched", sa.Integer, nullable=True),
        sa.Column("words_skipped", sa.Integer, nullable=True),
        sa.Column("words_substituted", sa.Integer, nullable=True),
        sa.Column("words_inserted", sa.Integer, nullable=True),
        sa.Column("oral_wpm", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_oral_readings_user_id", "oral_readings", ["user_id"])

    with op.batch_alter_table("questions") as batch:
        batch.add_column(sa.Column("model", sa.String(64), nullable=True))
        batch.add_column(sa.Column("prompt_version", sa.String(32), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("questions") as batch:
        batch.drop_column("prompt_version")
        batch.drop_column("model")
    op.drop_index("ix_oral_readings_user_id", table_name="oral_readings")
    op.drop_table("oral_readings")
    op.drop_index("ix_listening_sessions_user_id", table_name="listening_sessions")
    op.drop_table("listening_sessions")
    op.drop_index("ix_ai_usage_created_at", table_name="ai_usage")
    op.drop_index("ix_ai_usage_user_id", table_name="ai_usage")
    op.drop_table("ai_usage")
