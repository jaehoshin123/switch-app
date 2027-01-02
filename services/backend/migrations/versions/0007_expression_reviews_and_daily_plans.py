"""review by expression, daily plans and phrasal verb flow"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

# 전에 쓰던 기본 목표와 새 기본 목표. 직접 바꾼 목표는 그대로 둔다.
GOALS = {"word": (100, 4), "sentence": (1000, 3), "exam": (200, 2), "image": (100, 1)}


def upgrade() -> None:
    op.create_table(
        "user_expression_progress",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("track", sa.Text(), nullable=False),
        sa.Column("expression_group", sa.Text(), nullable=False),
        sa.Column("stage", sa.Integer(), nullable=False),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_expression_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "track", "expression_group", name=op.f("pk_user_expression_progress")
        ),
    )
    # 전에는 푼 횟수가 곧 단계였고 간격은 14일(4단계)이 끝이었다.
    op.execute(
        """
        INSERT INTO user_expression_progress
            (user_id, track, expression_group, stage, next_review_at, started_at)
        SELECT p.user_id, c.track, c.expression_group,
               LEAST(MAX(p.mastery), 4), MAX(p.next_review_at),
               MIN(p.first_seen_at)
        FROM user_content_progress p JOIN content_items c ON c.id = p.content_id
        GROUP BY p.user_id, c.track, c.expression_group
        """
    )
    op.drop_index("ix_user_content_progress_due", table_name="user_content_progress")
    op.drop_column("user_content_progress", "next_review_at")
    op.drop_column("user_content_progress", "mastery")

    op.create_table(
        "daily_plans",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("track", sa.Text(), nullable=False),
        sa.Column("target", sa.Integer(), nullable=False),
        sa.Column("reviews", sa.Integer(), nullable=False),
        sa.Column("carried", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_daily_plans_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "day", "track", name=op.f("pk_daily_plans")),
    )

    op.add_column("study_states", sa.Column("current_sense_id", sa.Text(), nullable=True))
    op.create_foreign_key(
        op.f("fk_study_states_current_sense_id_phrasal_verb_senses"),
        "study_states",
        "phrasal_verb_senses",
        ["current_sense_id"],
        ["id"],
    )
    op.drop_constraint(op.f("ck_study_states_mode"), "study_states", type_="check")
    op.create_check_constraint(
        op.f("ck_study_states_mode"),
        "study_states",
        "mode IN ('auto', 'new', 'review', 'mixed', 'random')",
    )
    op.alter_column("study_states", "mode", server_default="auto")
    op.execute("UPDATE study_states SET mode = 'auto' WHERE mode = 'new'")
    for track, (old, new) in GOALS.items():
        op.execute(f"UPDATE study_states SET goal = {new} WHERE track = '{track}' AND goal = {old}")


def downgrade() -> None:
    op.execute("UPDATE study_states SET mode = 'new' WHERE mode = 'auto'")
    op.alter_column("study_states", "mode", server_default="new")
    op.drop_constraint(op.f("ck_study_states_mode"), "study_states", type_="check")
    op.create_check_constraint(
        op.f("ck_study_states_mode"),
        "study_states",
        "mode IN ('new', 'review', 'mixed', 'random')",
    )
    op.drop_constraint(
        op.f("fk_study_states_current_sense_id_phrasal_verb_senses"),
        "study_states",
        type_="foreignkey",
    )
    op.drop_column("study_states", "current_sense_id")
    op.drop_table("daily_plans")
    op.add_column(
        "user_content_progress",
        sa.Column("mastery", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "user_content_progress",
        sa.Column(
            "next_review_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.execute(
        """
        UPDATE user_content_progress p SET mastery = e.stage, next_review_at = e.next_review_at
        FROM content_items c, user_expression_progress e
        WHERE c.id = p.content_id AND e.user_id = p.user_id AND e.track = c.track
          AND e.expression_group = c.expression_group
        """
    )
    op.alter_column("user_content_progress", "mastery", server_default=None)
    op.alter_column("user_content_progress", "next_review_at", server_default=None)
    op.create_index(
        "ix_user_content_progress_due", "user_content_progress", ["user_id", "next_review_at"]
    )
    op.drop_table("user_expression_progress")
