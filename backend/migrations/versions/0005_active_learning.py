"""active learning: passage_key_ideas, activity_attempts

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "passage_key_ideas",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("passage_id", sa.String(64), sa.ForeignKey("passages.id"), nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("review_status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("passage_id", "position", name="uq_key_idea_passage_position"),
    )
    op.create_index("ix_passage_key_ideas_passage_id", "passage_key_ideas", ["passage_id"])

    op.create_table(
        "activity_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "reading_session_id",
            sa.String(36),
            sa.ForeignKey("reading_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("question_id", sa.String(80), sa.ForeignKey("questions.id"), nullable=True),
        sa.Column("concept_id", sa.String(80), sa.ForeignKey("passage_key_ideas.id"), nullable=True),
        sa.Column("concept_text", sa.Text, nullable=True),
        sa.Column("language", sa.String(8), nullable=False),
        sa.Column("response_text", sa.Text, nullable=False),
        sa.Column("input_method", sa.String(8), nullable=False),
        sa.Column("raw_transcript", sa.Text, nullable=True),
        sa.Column("dictate_degraded", sa.String(32), nullable=True),
        sa.Column("revision_of", sa.String(36), sa.ForeignKey("activity_attempts.id"), nullable=True),
        sa.Column("evaluation", sa.JSON, nullable=True),
        sa.Column("evaluation_status", sa.String(8), nullable=False),
        sa.Column("evaluation_error", sa.String(64), nullable=True),
        sa.Column("model", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_activity_attempts_user_id", "activity_attempts", ["user_id"])
    op.create_index("ix_activity_attempts_reading_session_id", "activity_attempts", ["reading_session_id"])


def downgrade() -> None:
    op.drop_index("ix_activity_attempts_reading_session_id", table_name="activity_attempts")
    op.drop_index("ix_activity_attempts_user_id", table_name="activity_attempts")
    op.drop_table("activity_attempts")
    op.drop_index("ix_passage_key_ideas_passage_id", table_name="passage_key_ideas")
    op.drop_table("passage_key_ideas")
