from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.schemas.enums import FacilityType

_FACILITY_TYPES_SQL = ", ".join(f"'{item.value}'" for item in FacilityType)


class FacilityModel(Base):
    """ORM model representing a collection centre or laboratory."""

    __tablename__ = "facilities"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    organisation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    facility_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "organisation_id", "code", name="uq_facilities_org_code"
        ),
        CheckConstraint(
            f"facility_type IN ({_FACILITY_TYPES_SQL})",
            name="ck_facilities_type_valid",
        ),
        Index("ix_facilities_organisation_id", "organisation_id"),
    )
