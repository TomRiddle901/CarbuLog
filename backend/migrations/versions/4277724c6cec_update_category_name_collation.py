
"""update category name collation

Revision ID: 4277724c6cec
Revises: 4d3adddf24f2
Create Date: 2026-12-17 08:58:36.759033
"""

from typing import Sequence, Union

from alembic import op
from sqlalchemy.dialects import mysql


revision: str = '4277724c6cec'
down_revision: Union[str, Sequence[str], None] = '4d3adddf24f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        'categoria_spesa',
        'nome',
        existing_type=mysql.VARCHAR(
            length=200,
            collation='utf8mb4_uca1400_ai_ci'
        ),
        type_=mysql.VARCHAR(
            length=200,
            collation='uca1400_as_ci'
        ),
        existing_nullable=False
    )


def downgrade() -> None:
    op.alter_column(
        'categoria_spesa',
        'nome',
        existing_type=mysql.VARCHAR(
            length=200,
            collation='uca1400_as_ci'
        ),
        type_=mysql.VARCHAR(
            length=200,
            collation='utf8mb4_uca1400_ai_ci'
        ),
        existing_nullable=False
    )