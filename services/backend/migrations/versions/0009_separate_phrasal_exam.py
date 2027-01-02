"""separate the phrasal verb exam from the learning cards"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_sense_progress", sa.Column("studied_at", sa.DateTime(timezone=True), nullable=True)
    )
    # 전에 학습한 구동사 가운데 아직 문제를 안 푼 것은 시험에서 이어서 나온다.
    op.execute("UPDATE user_sense_progress SET studied_at = learned_at")
    op.add_column(
        "study_states",
        sa.Column("past_sense", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("study_states", "past_sense")
    op.drop_column("user_sense_progress", "studied_at")
