"""add pending in enum

Revision ID: 5e25b5bc8f91
Revises: 50b4d45a461f
Create Date: 2026-01-07 17:27:28.603095

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5e25b5bc8f91'
down_revision: Union[str, Sequence[str], None] = '50b4d45a461f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add the new enum value to the existing enum type
    op.execute("ALTER TYPE paymentstatus ADD VALUE IF NOT EXISTS 'pending'")
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # PostgreSQL doesn't support removing enum values directly
    # We need to recreate the enum type without 'pending'
    op.execute("""
        -- Create new enum type without 'pending'
        CREATE TYPE paymentstatus_new AS ENUM ('success', 'fail');
        
        -- Update the column to use new enum (only if no 'pending' values exist)
        ALTER TABLE payments ALTER COLUMN status TYPE paymentstatus_new USING status::text::paymentstatus_new;
        
        -- Drop old enum and rename new one
        DROP TYPE paymentstatus;
        ALTER TYPE paymentstatus_new RENAME TO paymentstatus;
    """)
