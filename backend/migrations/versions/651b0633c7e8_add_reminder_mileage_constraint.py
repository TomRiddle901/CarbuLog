"""add reminder mileage constraint

Revision ID: 651b0633c7e8
Revises: 8043eca604d2
Create Date: 2026-12-21 18:00:47.373659

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '651b0633c7e8'
down_revision: Union[str, Sequence[str], None] = '8043eca604d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_promemoria_chilometraggio_non_negativo",
        "promemoria",
        "chilometraggio_scadenza IS NULL OR chilometraggio_scadenza >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_promemoria_chilometraggio_non_negativo",
        "promemoria",
        type_="check"
    )