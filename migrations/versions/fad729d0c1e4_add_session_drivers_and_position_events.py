"""add session_drivers and position_events

Revision ID: fad729d0c1e4
Revises: c1aa744cd0ac
Create Date: 2026-12-11 19:24:27.685657

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fad729d0c1e4'
down_revision: Union[str, Sequence[str], None] = 'c1aa744cd0ac'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
