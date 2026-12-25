"""quiz and baseline: reading_sessions.purpose, questions, quiz_attempts, baselines

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reading_sessions") as batch:
        batch.add_column(sa.Column("purpose", sa.String(16), nullable=False, server_default="practice"))

    op.create_table(
        "questions",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("passage_id", sa.String(64), sa.ForeignKey("passages.id"), nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("prompt", sa.Text, nullable=False),
        sa.Column("options", sa.JSON, nullable=False),
        sa.Column("answer_index", sa.Integer, nullable=False),
        sa.Column("review_status", sa.String(16), nullable=False),
    )
    op.create_index("ix_questions_passage_id", "questions", ["passage_id"])

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "reading_session_id",
            sa.String(36),
            sa.ForeignKey("reading_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("answers", sa.JSON, nullable=False),
        sa.Column("correct", sa.Integer, nullable=False),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("accuracy", sa.Float, nullable=False),
        sa.Column("effective_wpm", sa.Float, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reading_session_id", "kind", name="uq_quiz_attempt_session_kind"),
    )
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"])

    op.create_table(
        "baselines",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(8), nullable=False),
        sa.Column("wpm", sa.Float, nullable=False),
        sa.Column("accuracy", sa.Float, nullable=False),
        sa.Column("effective_wpm", sa.Float, nullable=False),
        sa.Column("passages_used", sa.Integer, nullable=False),
        sa.Column("calibrated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "language", name="uq_baseline_user_language"),
    )
    op.create_index("ix_baselines_user_id", "baselines", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_baselines_user_id", table_name="baselines")
    op.drop_table("baselines")
    op.drop_index("ix_quiz_attempts_user_id", table_name="quiz_attempts")
    op.drop_table("quiz_attempts")
    op.drop_index("ix_questions_passage_id", table_name="questions")
    op.drop_table("questions")
    with op.batch_alter_table("reading_sessions") as batch:
        batch.drop_column("purpose")
