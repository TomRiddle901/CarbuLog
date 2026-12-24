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
    """Consente COLLABORATORE e LETTORE nelle condivisioni."""

    op.execute(
        "ALTER TABLE condivisione "
        "DROP CONSTRAINT ck_condivisione_ruolo"
    )

    op.execute(
        "ALTER TABLE condivisione "
        "ADD CONSTRAINT ck_condivisione_ruolo "
        "CHECK (ruolo IN ('COLLABORATORE', 'LETTORE'))"
    )


def downgrade() -> None:
    """Ripristina il vincolo originale, se non esistono LETTORI."""

    connessione = op.get_bind()

    lettori = connessione.execute(
        sa.text(
            "SELECT COUNT(*) FROM condivisione "
            "WHERE ruolo = 'LETTORE'"
        )
    ).scalar_one()

    if lettori > 0:
        raise RuntimeError(
            "Impossibile eseguire il downgrade: "
            "esistono condivisioni con ruolo LETTORE."
        )

    op.execute(
        "ALTER TABLE condivisione "
        "DROP CONSTRAINT ck_condivisione_ruolo"
    )

    op.execute(
        "ALTER TABLE condivisione "
        "ADD CONSTRAINT ck_condivisione_ruolo "
        "CHECK (ruolo = 'COLLABORATORE')"
    )