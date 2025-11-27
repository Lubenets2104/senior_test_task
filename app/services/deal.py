from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ForbiddenError, NotFoundError, ValidationError
from app.models.deal import Deal, DealStage, DealStatus, STAGE_ORDER
from app.models.organization import OrganizationMember, Role
from app.repositories.activity import ActivityRepository
from app.repositories.contact import ContactRepository
from app.repositories.deal import DealRepository
from app.schemas.deal import DealCreate, DealListParams, DealUpdate


class DealService:
    """Deal management service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.deal_repo = DealRepository(db)
        self.contact_repo = ContactRepository(db)
        self.activity_repo = ActivityRepository(db)

    async def list_deals(
        self,
        organization_id: int,
        params: DealListParams,
        current_member: OrganizationMember,
    ) -> tuple[Sequence[Deal], int]:
        """List deals with filters."""
        # Members can only see their own deals filter
        owner_id = params.owner_id
        if current_member.role == Role.MEMBER and owner_id is None:
            owner_id = current_member.user_id

        skip = (params.page - 1) * params.page_size

        deals = await self.deal_repo.get_by_organization(
            organization_id,
            status=params.status,
            stage=params.stage,
            owner_id=owner_id,
            min_amount=params.min_amount,
            max_amount=params.max_amount,
            order_by=params.order_by,
            order=params.order,
            skip=skip,
            limit=params.page_size,
        )

        total = await self.deal_repo.count_by_organization(
            organization_id,
            status=params.status,
            stage=params.stage,
            owner_id=owner_id,
            min_amount=params.min_amount,
            max_amount=params.max_amount,
        )

        return deals, total

    async def get_deal(
        self,
        deal_id: int,
        organization_id: int,
    ) -> Deal:
        """Get a deal by ID."""
        deal = await self.deal_repo.get_by_id(deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundError("Deal", deal_id)
        return deal

    async def create_deal(
        self,
        organization_id: int,
        data: DealCreate,
        current_member: OrganizationMember,
    ) -> Deal:
        """Create a new deal."""
        # Verify contact belongs to same organization
        contact = await self.contact_repo.get_by_id(data.contact_id)
        if not contact or contact.organization_id != organization_id:
            raise ValidationError(
                "Contact must belong to the same organization",
                details={"contact_id": data.contact_id},
            )

        return await self.deal_repo.create(
            organization_id=organization_id,
            contact_id=data.contact_id,
            owner_id=current_member.user_id,
            title=data.title,
            amount=data.amount,
            currency=data.currency,
            status=DealStatus.NEW,
            stage=DealStage.QUALIFICATION,
        )

    async def update_deal(
        self,
        deal_id: int,
        organization_id: int,
        data: DealUpdate,
        current_member: OrganizationMember,
    ) -> Deal:
        """Update a deal."""
        deal = await self.get_deal(deal_id, organization_id)

        # Members can only edit their own deals
        if (
            current_member.role == Role.MEMBER
            and deal.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only edit your own deals")

        update_data = data.model_dump(exclude_unset=True)

        # Validate status transition
        if "status" in update_data:
            new_status = update_data["status"]
            await self._validate_status_change(deal, new_status, update_data.get("amount"))

        # Validate stage transition
        if "stage" in update_data:
            new_stage = update_data["stage"]
            self._validate_stage_change(deal, new_stage, current_member)

        # Validate contact if changing
        if "contact_id" in update_data:
            contact = await self.contact_repo.get_by_id(update_data["contact_id"])
            if not contact or contact.organization_id != organization_id:
                raise ValidationError(
                    "Contact must belong to the same organization",
                    details={"contact_id": update_data["contact_id"]},
                )

        # Track status/stage changes for activity
        old_status = deal.status
        old_stage = deal.stage

        # Update deal
        deal = await self.deal_repo.update(deal, **update_data)

        # Create activity records
        if "status" in update_data and update_data["status"] != old_status:
            await self.activity_repo.create_status_changed(
                deal_id=deal.id,
                author_id=current_member.user_id,
                old_status=old_status.value if hasattr(old_status, "value") else str(old_status),
                new_status=update_data["status"].value if hasattr(update_data["status"], "value") else str(update_data["status"]),
            )

        if "stage" in update_data and update_data["stage"] != old_stage:
            await self.activity_repo.create_stage_changed(
                deal_id=deal.id,
                author_id=current_member.user_id,
                old_stage=old_stage.value if hasattr(old_stage, "value") else str(old_stage),
                new_stage=update_data["stage"].value if hasattr(update_data["stage"], "value") else str(update_data["stage"]),
            )

        return deal

    async def _validate_status_change(
        self,
        deal: Deal,
        new_status: DealStatus,
        new_amount: float | None = None,
    ) -> None:
        """Validate status transition rules."""
        # Cannot close deal as won with amount <= 0
        if new_status == DealStatus.WON:
            amount = new_amount if new_amount is not None else deal.amount
            if amount <= 0:
                raise ValidationError(
                    "Cannot close deal as won with amount <= 0",
                    details={"amount": float(amount)},
                )

    def _validate_stage_change(
        self,
        deal: Deal,
        new_stage: DealStage,
        current_member: OrganizationMember,
    ) -> None:
        """Validate stage transition rules."""
        current_order = STAGE_ORDER.get(deal.stage, 0)
        new_order = STAGE_ORDER.get(new_stage, 0)

        # Members cannot move stage backward
        if new_order < current_order and not current_member.is_admin_or_owner():
            raise ForbiddenError(
                "Only admins and owners can move stage backward"
            )

    async def delete_deal(
        self,
        deal_id: int,
        organization_id: int,
        current_member: OrganizationMember,
    ) -> None:
        """Delete a deal."""
        deal = await self.get_deal(deal_id, organization_id)

        # Members can only delete their own deals
        if (
            current_member.role == Role.MEMBER
            and deal.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only delete your own deals")

        await self.deal_repo.delete(deal)
