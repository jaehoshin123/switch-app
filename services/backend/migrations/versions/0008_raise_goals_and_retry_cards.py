"""raise the default daily goals and let a card be tried again"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

# 전 기본 목표와 새 기본 목표. 직접 바꾼 목표는 그대로 둔다.
GOALS = {"word": (4, 50), "sentence": (3, 7), "exam": (2, 10), "image": (1, 5)}


def upgrade() -> None:
    op.add_column(
        "study_states",
        sa.Column("retried", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    for track, (old, new) in GOALS.items():
        op.execute(f"UPDATE study_states SET goal = {new} WHERE track = '{track}' AND goal = {old}")
    # 오늘 할 양은 다음에 열 때 새 목표로 다시 정한다.
    op.execute(
        """
        DELETE FROM daily_plans p USING users u
        WHERE u.id = p.user_id AND p.day = (now() AT TIME ZONE u.timezone)::date
        """
    )


def downgrade() -> None:
    op.drop_column("study_states", "retried")
    for track, (old, new) in GOALS.items():
        op.execute(f"UPDATE study_states SET goal = {old} WHERE track = '{track}' AND goal = {new}")
