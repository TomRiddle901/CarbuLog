
"""update_category_unique_constraint

Revision ID: 1dac9c7d0b7a
Revises: 15ff6e585e0b
Create Date: 2026-12-15 09:13:26.224188

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1dac9c7d0b7a'
down_revision: Union[str, Sequence[str], None] = '15ff6e585e0b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Rimuove temporaneamente la chiave esterna ricorsiva.
    op.drop_constraint(
        'categoria_spesa_ibfk_1',
        'categoria_spesa',
        type_='foreignkey'
    )

    # Rimuove il vecchio indice UNIQUE.
    op.drop_index(
        'uq_categoria_spesa_padre_nome',
        table_name='categoria_spesa'
    )

    # Crea il nuovo indice UNIQUE.
    op.create_unique_constraint(
        'uq_categoria_spesa_utente_padre_nome',
        'categoria_spesa',
        ['utente_id', 'categoria_padre_id', 'nome']
    )

    # Ripristina la chiave esterna ricorsiva.
    op.create_foreign_key(
        'categoria_spesa_ibfk_1',
        'categoria_spesa',
        'categoria_spesa',
        ['categoria_padre_id'],
        ['id_categoria'],
        ondelete='RESTRICT'
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Rimuove temporaneamente la chiave esterna ricorsiva.
    op.drop_constraint(
        'categoria_spesa_ibfk_1',
        'categoria_spesa',
        type_='foreignkey'
    )

    # Rimuove il nuovo indice UNIQUE.
    op.drop_constraint(
        'uq_categoria_spesa_utente_padre_nome',
        'categoria_spesa',
        type_='unique'
    )

    # Ripristina il vecchio indice UNIQUE.
    op.create_unique_constraint(
        'uq_categoria_spesa_padre_nome',
        'categoria_spesa',
        ['categoria_padre_id', 'nome']
    )

    # Ripristina la chiave esterna ricorsiva.
    op.create_foreign_key(
        'categoria_spesa_ibfk_1',
        'categoria_spesa',
        'categoria_spesa',
        ['categoria_padre_id'],
        ['id_categoria'],
        ondelete='RESTRICT'
    )