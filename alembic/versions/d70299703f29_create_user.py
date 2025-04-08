"""create-user

Revision ID: d70299703f29
Revises: fc3821d05159
Create Date: 2025-04-07 23:57:18.963564

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd70299703f29'
down_revision: Union[str, None] = 'fc3821d05159'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
