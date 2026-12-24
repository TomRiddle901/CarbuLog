"""allow reader role in sharing

Revision ID: f1e074131af5
Revises: 651b0633c7e8
Create Date: 2026-12-24 14:59:49.540108

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f1e074131af5'
down_revision: Union[str, Sequence[str], None] = '651b0633c7e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
