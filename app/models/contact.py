from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.deal import Deal
    from app.models.organization import Organization
    from app.models.user import User


class Contact(Base, TimestampMixin):
    __tablename__ = "contacts"
    __table_args__ = (
        # Composite index for filtering by organization and owner
        Index("ix_contacts_org_owner", "organization_id", "owner_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Relationships
    organization: Mapped["Organization"] = relationship()
    owner: Mapped["User"] = relationship()
    deals: Mapped[list["Deal"]] = relationship(back_populates="contact")
