"""create specimens table

Revision ID: 0001
Revises:
Create Date: 2026-12-31 15:05:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "specimens",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("collection_facility", sa.String(length=50), nullable=False),
        sa.Column("current_facility", sa.String(length=50), nullable=False),
        sa.Column("state", sa.String(length=30), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version >= 1", name="ck_specimens_version_positive"),
        sa.CheckConstraint(
            "type IN ('blood', 'urine', 'saliva', 'tissue', 'swab', 'other')",
            name="ck_specimens_type_valid",
        ),
        sa.CheckConstraint(
            "state IN ('REGISTERED', 'IN_TRANSIT', 'RECEIVED', 'PROCESSING', 'COMPLETED')",
            name="ck_specimens_state_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimens_state", "specimens", ["state"], unique=False)
    op.create_index(
        "ix_specimens_current_facility",
        "specimens",
        ["current_facility"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_specimens_current_facility", table_name="specimens")
    op.drop_index("ix_specimens_state", table_name="specimens")
    op.drop_table("specimens")
