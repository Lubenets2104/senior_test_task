from datetime import date

from fastapi import APIRouter, Query, status

from app.api.v1.dependencies import DBSession, OrgContext
from app.schemas.task import TaskCreate, TaskListParams, TaskResponse, TaskUpdate
from app.services.task import TaskService

router = APIRouter()


@router.get(
    "",
    response_model=list[TaskResponse],
    summary="List tasks",
)
async def list_tasks(
    org_context: OrgContext,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    deal_id: int | None = Query(default=None),
    only_open: bool = Query(default=False),
    due_before: date | None = Query(default=None),
    due_after: date | None = Query(default=None),
) -> list[TaskResponse]:
    """
    Get all tasks for the organization with optional filters.
    """
    params = TaskListParams(
        page=page,
        page_size=page_size,
        deal_id=deal_id,
        only_open=only_open,
        due_before=due_before,
        due_after=due_after,
    )

    service = TaskService(db)
    tasks = await service.list_tasks(
        org_context.organization_id,
        params,
        org_context,
    )

    return [TaskResponse.model_validate(t) for t in tasks]


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get task",
)
async def get_task(
    task_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> TaskResponse:
    """
    Get a task by ID.
    """
    service = TaskService(db)
    task = await service.get_task(task_id, org_context.organization_id)
    return TaskResponse.model_validate(task)


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create task",
)
async def create_task(
    data: TaskCreate,
    org_context: OrgContext,
    db: DBSession,
) -> TaskResponse:
    """
    Create a new task for a deal.
    Members can only create tasks for their own deals.
    Due date cannot be in the past.
    """
    service = TaskService(db)
    task = await service.create_task(
        org_context.organization_id,
        data,
        org_context,
    )
    return TaskResponse.model_validate(task)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update task",
)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    org_context: OrgContext,
    db: DBSession,
) -> TaskResponse:
    """
    Update a task.
    Members can only update tasks on their own deals.
    """
    service = TaskService(db)
    task = await service.update_task(
        task_id,
        org_context.organization_id,
        data,
        org_context,
    )
    return TaskResponse.model_validate(task)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete task",
)
async def delete_task(
    task_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> None:
    """
    Delete a task.
    Members can only delete tasks on their own deals.
    """
    service = TaskService(db)
    await service.delete_task(
        task_id,
        org_context.organization_id,
        org_context,
    )
