
"""add_category_owner

Revision ID: 15ff6e585e0b
Revises: 7bfc4855ccda
Create Date: 2026-12-15 09:05:47.051295

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '15ff6e585e0b'
down_revision: Union[str, Sequence[str], None] = '7bfc4855ccda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'categoria_spesa',
        sa.Column('utente_id', sa.Integer(), nullable=True)
    )

    op.create_foreign_key(
        'fk_categoria_spesa_utente_id_utente',
        'categoria_spesa',
        'utente',
        ['utente_id'],
        ['id_utente'],
        ondelete='RESTRICT'
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        'fk_categoria_spesa_utente_id_utente',
        'categoria_spesa',
        type_='foreignkey'
    )

    op.drop_column('categoria_spesa', 'utente_id')