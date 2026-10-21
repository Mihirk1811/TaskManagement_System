"""testing

Revision ID: 26d3f2945408
Revises: 
Create Date: 2026-10-14 12:37:11.398071

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '26d3f2945408'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
