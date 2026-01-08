"""Initial migration

Revision ID: a6e75dd28768
Revises: 559780beea63
Create Date: 2026-01-06 12:11:24.549461

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a6e75dd28768'
down_revision: Union[str, Sequence[str], None] = '559780beea63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
