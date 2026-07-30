"""rename registrations to enrollments

Revision ID: 3dae003b9c32
Revises: 58ec0c9a68ba
Create Date: 2026-07-29 18:07:01.569357

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3dae003b9c32'
down_revision: Union[str, Sequence[str], None] = '58ec0c9a68ba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.rename_table("registrations", "enrollments")


def downgrade() -> None:
    """Downgrade schema."""
    op.rename_table("enrollments", "registrations")
