from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.facility import FacilityModel
from app.schemas.enums import SpecimenState, SpecimenType

_SPECIMEN_TYPES_SQL = ", ".join(f"'{item.value}'" for item in SpecimenType)
_SPECIMEN_STATES_SQL = ", ".join(f"'{item.value}'" for item in SpecimenState)


class SpecimenModel(Base):
    """ORM model representing a registered biological specimen."""

    __tablename__ = "specimens"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    organisation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    collection_facility_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
    )
    current_facility_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
    )
    state: Mapped[str] = mapped_column(String(30), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    collection_facility_rel: Mapped[FacilityModel] = relationship(
        foreign_keys=[collection_facility_id]
    )
    current_facility_rel: Mapped[FacilityModel] = relationship(
        foreign_keys=[current_facility_id]
    )

    __table_args__ = (
        CheckConstraint("version >= 1", name="ck_specimens_version_positive"),
        CheckConstraint(
            f"type IN ({_SPECIMEN_TYPES_SQL})",
            name="ck_specimens_type_valid",
        ),
        CheckConstraint(
            f"state IN ({_SPECIMEN_STATES_SQL})",
            name="ck_specimens_state_valid",
        ),
        Index("ix_specimens_org_state", "organisation_id", "state"),
        Index("ix_specimens_current_facility_id", "current_facility_id"),
    )
