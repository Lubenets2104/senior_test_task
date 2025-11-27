from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UpdateTimestampMixin

if TYPE_CHECKING:
    from app.models.activity import Activity
    from app.models.contact import Contact
    from app.models.organization import Organization
    from app.models.task import Task
    from app.models.user import User


class DealStatus(str, Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WON = "won"
    LOST = "lost"


class DealStage(str, Enum):
    QUALIFICATION = "qualification"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED = "closed"


# Stage ordering for validation
STAGE_ORDER = {
    DealStage.QUALIFICATION: 0,
    DealStage.PROPOSAL: 1,
    DealStage.NEGOTIATION: 2,
    DealStage.CLOSED: 3,
}


class Deal(Base, UpdateTimestampMixin):
    __tablename__ = "deals"
    __table_args__ = (
        # Composite index for filtering by organization and status
        Index("ix_deals_org_status", "organization_id", "status"),
        # Composite index for filtering by organization and stage
        Index("ix_deals_org_stage", "organization_id", "stage"),
        # Index for filtering by owner within organization
        Index("ix_deals_org_owner", "organization_id", "owner_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[int] = mapped_column(
        ForeignKey("contacts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[DealStatus] = mapped_column(String(20), nullable=False, default=DealStatus.NEW, index=True)
    stage: Mapped[DealStage] = mapped_column(
        String(20), nullable=False, default=DealStage.QUALIFICATION, index=True
    )

    # Relationships
    organization: Mapped["Organization"] = relationship()
    contact: Mapped["Contact"] = relationship(back_populates="deals")
    owner: Mapped["User"] = relationship()
    tasks: Mapped[list["Task"]] = relationship(back_populates="deal", cascade="all, delete-orphan")
    activities: Mapped[list["Activity"]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )
