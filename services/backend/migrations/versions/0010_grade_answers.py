"""grade answers instead of counting every card that was passed as correct"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 전 기록은 맞았는지 알 수 없어 비워 둔다. 정답률에서 빠진다.
    for table in ("study_attempts", "study_states"):
        op.add_column(table, sa.Column("correct", sa.Boolean(), nullable=True))
        op.add_column(table, sa.Column("corrected", sa.Text(), nullable=True))
        op.add_column(table, sa.Column("note", sa.Text(), nullable=True))
    op.add_column("study_states", sa.Column("first_try", JSONB(), nullable=True))
    op.drop_column("study_states", "retried")


def downgrade() -> None:
    op.add_column(
        "study_states",
        sa.Column("retried", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.drop_column("study_states", "first_try")
    for table in ("study_attempts", "study_states"):
        for column in ("correct", "corrected", "note"):
            op.drop_column(table, column)
