"""add auth, rbac, tenancy tables and specimen foreign keys

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-31 16:26:00.000000
"""

from typing import Sequence, Union
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ROLES_TABLE = sa.table(
    "roles",
    sa.column("id", sa.Uuid(as_uuid=True)),
    sa.column("name", sa.String(length=50)),
)


def upgrade() -> None:
    op.create_table(
        "organisations",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_organisations_code"),
    )

    op.create_table(
        "facilities",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organisation_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("facility_type", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "facility_type IN ('COLLECTION', 'LAB', 'BOTH')",
            name="ck_facilities_type_valid",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"], ["organisations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organisation_id", "code", name="uq_facilities_org_code"),
    )
    op.create_index(
        "ix_facilities_organisation_id",
        "facilities",
        ["organisation_id"],
        unique=False,
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organisation_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organisation_id"], ["organisations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index(
        "ix_users_organisation_id", "users", ["organisation_id"], unique=False
    )

    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_roles_name"),
    )
    op.bulk_insert(
        _ROLES_TABLE,
        [
            {"id": uuid4(), "name": "COLLECTOR"},
            {"id": uuid4(), "name": "CUSTODIAN"},
            {"id": uuid4(), "name": "LABORATORY_OPERATOR"},
        ],
    )

    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("role_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id"),
    )

    op.create_table(
        "user_permissions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("facility_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("permission", sa.String(length=80), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["facility_id"], ["facilities.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "facility_id",
            "permission",
            name="uq_user_permissions_user_facility_perm",
        ),
    )
    op.create_index(
        "ix_user_permissions_user_id",
        "user_permissions",
        ["user_id"],
        unique=False,
    )

    # Note: expects `specimens` to be empty (or manually backfilled) before upgrade.
    op.drop_index("ix_specimens_current_facility", table_name="specimens")
    op.drop_index("ix_specimens_state", table_name="specimens")
    with op.batch_alter_table("specimens") as batch_op:
        batch_op.drop_column("collection_facility")
        batch_op.drop_column("current_facility")
        batch_op.add_column(
            sa.Column("organisation_id", sa.Uuid(as_uuid=True), nullable=False)
        )
        batch_op.add_column(
            sa.Column("collection_facility_id", sa.Uuid(as_uuid=True), nullable=False)
        )
        batch_op.add_column(
            sa.Column("current_facility_id", sa.Uuid(as_uuid=True), nullable=False)
        )
        batch_op.create_foreign_key(
            "fk_specimens_organisation_id",
            "organisations",
            ["organisation_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_specimens_collection_facility_id",
            "facilities",
            ["collection_facility_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_specimens_current_facility_id",
            "facilities",
            ["current_facility_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    op.create_index(
        "ix_specimens_org_state",
        "specimens",
        ["organisation_id", "state"],
        unique=False,
    )
    op.create_index(
        "ix_specimens_current_facility_id",
        "specimens",
        ["current_facility_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_specimens_current_facility_id", table_name="specimens")
    op.drop_index("ix_specimens_org_state", table_name="specimens")
    with op.batch_alter_table("specimens") as batch_op:
        batch_op.drop_constraint("fk_specimens_current_facility_id", type_="foreignkey")
        batch_op.drop_constraint(
            "fk_specimens_collection_facility_id", type_="foreignkey"
        )
        batch_op.drop_constraint("fk_specimens_organisation_id", type_="foreignkey")
        batch_op.drop_column("current_facility_id")
        batch_op.drop_column("collection_facility_id")
        batch_op.drop_column("organisation_id")
        batch_op.add_column(
            sa.Column("collection_facility", sa.String(length=50), nullable=False)
        )
        batch_op.add_column(
            sa.Column("current_facility", sa.String(length=50), nullable=False)
        )

    op.create_index("ix_specimens_state", "specimens", ["state"], unique=False)
    op.create_index(
        "ix_specimens_current_facility",
        "specimens",
        ["current_facility"],
        unique=False,
    )

    op.drop_index("ix_user_permissions_user_id", table_name="user_permissions")
    op.drop_table("user_permissions")
    op.drop_table("user_roles")
    op.drop_table("roles")
    op.drop_index("ix_users_organisation_id", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_facilities_organisation_id", table_name="facilities")
    op.drop_table("facilities")
    op.drop_table("organisations")
