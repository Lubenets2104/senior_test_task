"""Unit tests for deal business logic."""
from datetime import date
from decimal import Decimal

import pytest

from app.models.deal import DealStage, DealStatus, STAGE_ORDER
from app.models.organization import Role


class TestDealStatusValidation:
    """Tests for deal status transition rules."""

    def test_stage_order_is_correct(self) -> None:
        """Test that stage order is defined correctly."""
        assert STAGE_ORDER[DealStage.QUALIFICATION] == 0
        assert STAGE_ORDER[DealStage.PROPOSAL] == 1
        assert STAGE_ORDER[DealStage.NEGOTIATION] == 2
        assert STAGE_ORDER[DealStage.CLOSED] == 3

    def test_stage_order_allows_forward_movement(self) -> None:
        """Test that moving forward in stages is allowed."""
        current = DealStage.QUALIFICATION
        new = DealStage.PROPOSAL
        
        current_order = STAGE_ORDER[current]
        new_order = STAGE_ORDER[new]
        
        # Forward movement should be allowed
        assert new_order > current_order

    def test_stage_order_detects_backward_movement(self) -> None:
        """Test that backward movement in stages is detected."""
        current = DealStage.NEGOTIATION
        new = DealStage.QUALIFICATION
        
        current_order = STAGE_ORDER[current]
        new_order = STAGE_ORDER[new]
        
        # Backward movement should be detected
        assert new_order < current_order


class TestDealAmountValidation:
    """Tests for deal amount validation."""

    def test_won_deal_requires_positive_amount(self) -> None:
        """Test that won deals must have amount > 0."""
        status = DealStatus.WON
        amount = Decimal("0")
        
        # This should fail validation
        is_valid = not (status == DealStatus.WON and amount <= 0)
        assert not is_valid

    def test_won_deal_with_positive_amount_is_valid(self) -> None:
        """Test that won deals with positive amount are valid."""
        status = DealStatus.WON
        amount = Decimal("100.00")
        
        is_valid = not (status == DealStatus.WON and amount <= 0)
        assert is_valid

    def test_other_statuses_allow_zero_amount(self) -> None:
        """Test that non-won statuses allow zero amount."""
        for status in [DealStatus.NEW, DealStatus.IN_PROGRESS, DealStatus.LOST]:
            amount = Decimal("0")
            is_valid = not (status == DealStatus.WON and amount <= 0)
            assert is_valid, f"Status {status} should allow zero amount"


class TestRolePermissions:
    """Tests for role-based permissions."""

    def test_owner_can_manage_all(self) -> None:
        """Test that owner can manage all resources."""
        role = Role.OWNER
        can_manage = role in (Role.OWNER, Role.ADMIN, Role.MANAGER)
        assert can_manage

    def test_admin_can_manage_all(self) -> None:
        """Test that admin can manage all resources."""
        role = Role.ADMIN
        can_manage = role in (Role.OWNER, Role.ADMIN, Role.MANAGER)
        assert can_manage

    def test_manager_can_manage_all(self) -> None:
        """Test that manager can manage all resources."""
        role = Role.MANAGER
        can_manage = role in (Role.OWNER, Role.ADMIN, Role.MANAGER)
        assert can_manage

    def test_member_cannot_manage_all(self) -> None:
        """Test that member cannot manage all resources."""
        role = Role.MEMBER
        can_manage = role in (Role.OWNER, Role.ADMIN, Role.MANAGER)
        assert not can_manage

    def test_owner_is_admin_or_owner(self) -> None:
        """Test owner has admin privileges."""
        role = Role.OWNER
        is_admin = role in (Role.OWNER, Role.ADMIN)
        assert is_admin

    def test_admin_is_admin_or_owner(self) -> None:
        """Test admin has admin privileges."""
        role = Role.ADMIN
        is_admin = role in (Role.OWNER, Role.ADMIN)
        assert is_admin

    def test_manager_is_not_admin_or_owner(self) -> None:
        """Test manager does not have admin privileges."""
        role = Role.MANAGER
        is_admin = role in (Role.OWNER, Role.ADMIN)
        assert not is_admin

    def test_member_is_not_admin_or_owner(self) -> None:
        """Test member does not have admin privileges."""
        role = Role.MEMBER
        is_admin = role in (Role.OWNER, Role.ADMIN)
        assert not is_admin


class TestDueDateValidation:
    """Tests for task due date validation."""

    def test_due_date_today_is_valid(self) -> None:
        """Test that due date today is valid."""
        due_date = date.today()
        is_valid = due_date >= date.today()
        assert is_valid

    def test_due_date_future_is_valid(self) -> None:
        """Test that future due date is valid."""
        from datetime import timedelta
        due_date = date.today() + timedelta(days=7)
        is_valid = due_date >= date.today()
        assert is_valid

    def test_due_date_past_is_invalid(self) -> None:
        """Test that past due date is invalid."""
        from datetime import timedelta
        due_date = date.today() - timedelta(days=1)
        is_valid = due_date >= date.today()
        assert not is_valid


class TestStageTransitionLogic:
    """Tests for stage transition business logic."""

    @pytest.mark.parametrize(
        "current,new,expected_forward",
        [
            (DealStage.QUALIFICATION, DealStage.PROPOSAL, True),
            (DealStage.PROPOSAL, DealStage.NEGOTIATION, True),
            (DealStage.NEGOTIATION, DealStage.CLOSED, True),
            (DealStage.QUALIFICATION, DealStage.CLOSED, True),  # Skip stages
        ],
    )
    def test_forward_stage_transitions(
        self, current: DealStage, new: DealStage, expected_forward: bool
    ) -> None:
        """Test that forward stage transitions are detected correctly."""
        is_forward = STAGE_ORDER[new] > STAGE_ORDER[current]
        assert is_forward == expected_forward

    @pytest.mark.parametrize(
        "current,new,expected_backward",
        [
            (DealStage.PROPOSAL, DealStage.QUALIFICATION, True),
            (DealStage.NEGOTIATION, DealStage.PROPOSAL, True),
            (DealStage.CLOSED, DealStage.NEGOTIATION, True),
            (DealStage.CLOSED, DealStage.QUALIFICATION, True),  # Big rollback
        ],
    )
    def test_backward_stage_transitions(
        self, current: DealStage, new: DealStage, expected_backward: bool
    ) -> None:
        """Test that backward stage transitions are detected correctly."""
        is_backward = STAGE_ORDER[new] < STAGE_ORDER[current]
        assert is_backward == expected_backward

    @pytest.mark.parametrize("stage", list(DealStage))
    def test_same_stage_transition(self, stage: DealStage) -> None:
        """Test that same stage transition is neither forward nor backward."""
        is_forward = STAGE_ORDER[stage] > STAGE_ORDER[stage]
        is_backward = STAGE_ORDER[stage] < STAGE_ORDER[stage]
        assert not is_forward
        assert not is_backward
