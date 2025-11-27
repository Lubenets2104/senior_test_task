from datetime import date
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ForbiddenError, NotFoundError, ValidationError
from app.models.organization import OrganizationMember, Role
from app.models.task import Task
from app.repositories.activity import ActivityRepository
from app.repositories.deal import DealRepository
from app.repositories.task import TaskRepository
from app.schemas.task import TaskCreate, TaskListParams, TaskUpdate


class TaskService:
    """Task management service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.task_repo = TaskRepository(db)
        self.deal_repo = DealRepository(db)
        self.activity_repo = ActivityRepository(db)

    async def list_tasks(
        self,
        organization_id: int,
        params: TaskListParams,
        current_member: OrganizationMember,
    ) -> Sequence[Task]:
        """List tasks with filters."""
        return await self.task_repo.get_by_organization(
            organization_id,
            deal_id=params.deal_id,
            only_open=params.only_open,
            due_before=params.due_before,
            due_after=params.due_after,
            skip=(params.page - 1) * params.page_size,
            limit=params.page_size,
        )

    async def get_task(
        self,
        task_id: int,
        organization_id: int,
    ) -> Task:
        """Get a task by ID."""
        task = await self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundError("Task", task_id)

        # Verify task's deal belongs to organization
        deal = await self.deal_repo.get_by_id(task.deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundError("Task", task_id)

        return task

    async def create_task(
        self,
        organization_id: int,
        data: TaskCreate,
        current_member: OrganizationMember,
    ) -> Task:
        """Create a new task."""
        # Verify deal belongs to organization
        deal = await self.deal_repo.get_by_id(data.deal_id)
        if not deal or deal.organization_id != organization_id:
            raise ValidationError(
                "Deal must belong to the same organization",
                details={"deal_id": data.deal_id},
            )

        # Members can only create tasks for their own deals
        if (
            current_member.role == Role.MEMBER
            and deal.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only create tasks for your own deals")

        # Validate due_date is not in past
        if data.due_date is not None and data.due_date < date.today():
            raise ValidationError(
                "Due date cannot be in the past",
                details={"due_date": str(data.due_date)},
            )

        task = await self.task_repo.create(
            deal_id=data.deal_id,
            title=data.title,
            description=data.description,
            due_date=data.due_date,
            is_done=False,
        )

        # Create activity for task creation
        await self.activity_repo.create_task_created(
            deal_id=deal.id,
            author_id=current_member.user_id,
            task_title=data.title,
        )

        return task

    async def update_task(
        self,
        task_id: int,
        organization_id: int,
        data: TaskUpdate,
        current_member: OrganizationMember,
    ) -> Task:
        """Update a task."""
        task = await self.get_task(task_id, organization_id)

        # Get deal to check ownership
        deal = await self.deal_repo.get_by_id(task.deal_id)

        # Members can only edit tasks on their own deals
        if (
            current_member.role == Role.MEMBER
            and deal
            and deal.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only edit tasks on your own deals")

        update_data = data.model_dump(exclude_unset=True)

        # Validate due_date is not in past (only for new dates)
        if "due_date" in update_data and update_data["due_date"] is not None:
            if update_data["due_date"] < date.today():
                raise ValidationError(
                    "Due date cannot be in the past",
                    details={"due_date": str(update_data["due_date"])},
                )

        return await self.task_repo.update(task, **update_data)

    async def delete_task(
        self,
        task_id: int,
        organization_id: int,
        current_member: OrganizationMember,
    ) -> None:
        """Delete a task."""
        task = await self.get_task(task_id, organization_id)

        # Get deal to check ownership
        deal = await self.deal_repo.get_by_id(task.deal_id)

        # Members can only delete tasks on their own deals
        if (
            current_member.role == Role.MEMBER
            and deal
            and deal.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only delete tasks on your own deals")

        await self.task_repo.delete(task)
