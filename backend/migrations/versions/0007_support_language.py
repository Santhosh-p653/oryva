"""translation: user_settings.support_language, reading_sessions.assisted, translation_cache

Revision ID: 0007
Revises: 0006
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("user_settings") as batch:
        batch.add_column(sa.Column("support_language", sa.String(8), nullable=False, server_default="en"))
    with op.batch_alter_table("reading_sessions") as batch:
        batch.add_column(sa.Column("assisted", sa.Boolean, nullable=False, server_default=sa.false()))
    op.create_table(
        "translation_cache",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("model", sa.String(32), nullable=False),
        sa.Column("source_language", sa.String(8), nullable=False),
        sa.Column("target_language", sa.String(8), nullable=False),
        sa.Column("translated_text", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("translation_cache")
    with op.batch_alter_table("reading_sessions") as batch:
        batch.drop_column("assisted")
    with op.batch_alter_table("user_settings") as batch:
        batch.drop_column("support_language")
