"""add queued test run status

Revision ID: e3b54b08b52c
Revises: ce2ff077c434
Create Date: 2026-12-30 00:31:37.077516

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e3b54b08b52c'
down_revision: Union[str, Sequence[str], None] = 'ce2ff077c434'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    """Upgrade schema."""

    op.drop_constraint(
        "ck_test_runs_status",
        "test_runs",
        type_="check"
    )

    op.create_check_constraint(
        "ck_test_runs_status",
        "test_runs",
        "status IN ('pending', 'queued', 'running', 'completed', 'failed')"
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.execute(
        "UPDATE test_runs SET status = 'pending' "
        "WHERE status = 'queued'"
    )

    op.drop_constraint(
        "ck_test_runs_status",
        "test_runs",
        type_="check"
    )

    op.create_check_constraint(
        "ck_test_runs_status",
        "test_runs",
        "status IN ('pending', 'running', 'completed', 'failed')"
    )
