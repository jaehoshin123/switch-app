"""add word track"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABLES = ("content_items", "study_states")


def allow(tracks: str) -> None:
    for table in TABLES:
        name = op.f(f"ck_{table}_track")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"track IN ({tracks})")


def upgrade() -> None:
    allow("'word', 'sentence', 'exam', 'image'")


def downgrade() -> None:
    op.execute("DELETE FROM study_states WHERE track = 'word'")
    for table in ("study_attempts", "user_content_progress", "favorites", "alternative_answers"):
        op.execute(
            f"DELETE FROM {table} WHERE content_id IN "
            "(SELECT id FROM content_items WHERE track = 'word')"
        )
    op.execute("DELETE FROM content_items WHERE track = 'word'")
    allow("'sentence', 'exam', 'image'")
