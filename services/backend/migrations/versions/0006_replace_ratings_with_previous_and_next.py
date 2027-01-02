"""replace ratings with previous and next"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("study_attempts", "rating", existing_type=sa.Text(), nullable=True)
    op.drop_column("user_content_progress", "success_count")
    op.add_column("study_states", sa.Column("past_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        op.f("fk_study_states_past_id_study_attempts"),
        "study_states",
        "study_attempts",
        ["past_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_study_states_past_id_study_attempts"), "study_states", type_="foreignkey"
    )
    op.drop_column("study_states", "past_id")
    op.add_column(
        "user_content_progress",
        sa.Column("success_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.alter_column("user_content_progress", "success_count", server_default=None)
    op.execute("UPDATE study_attempts SET rating = 'good' WHERE rating IS NULL")
    op.alter_column("study_attempts", "rating", existing_type=sa.Text(), nullable=False)
