"""migration template

Revision ID: <revision_id>
Revises: <down_revision>
Create Date: <yyyy-mm-dd hh:mm:ss>
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "<revision_id>"
down_revision: Union[str, None] = "<down_revision>"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Additive changes first (columns/tables/indexes)
    # op.add_column("jobs", sa.Column("new_col", sa.Text(), nullable=True))
    # op.create_index("ix_jobs_tenant_created", "jobs", ["tenant_id", "created_at"], unique=False)

    # 2) Optional backfill
    # op.execute("UPDATE jobs SET new_col = 'value' WHERE new_col IS NULL")

    # 3) Optional constraint tighten after backfill
    # op.alter_column("jobs", "new_col", nullable=False)
    pass


def downgrade() -> None:
    # Reverse order of upgrade operations.
    # op.drop_index("ix_jobs_tenant_created", table_name="jobs")
    # op.drop_column("jobs", "new_col")
    pass
