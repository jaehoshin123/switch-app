"""store image file names instead of web paths"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE image_assets SET storage_key = replace(storage_key, '/images/', '')")


def downgrade() -> None:
    op.execute("UPDATE image_assets SET storage_key = '/images/' || storage_key")
