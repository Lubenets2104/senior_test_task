"""Contact management endpoints."""
from fastapi import APIRouter, Query, status

from app.api.v1.dependencies import DBSession, OrgContext
from app.schemas.base import PaginatedResponse
from app.schemas.contact import ContactCreate, ContactListParams, ContactResponse, ContactUpdate
from app.services.contact import ContactService

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[ContactResponse],
    summary="List contacts",
    description="""
Get all contacts for the organization with optional filters.

**Filters:**
- `search`: Search by name or email (case-insensitive)
- `owner_id`: Filter by contact owner (requires manager+ role)

**Pagination:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (max: 100)
    """,
    responses={
        200: {"description": "Paginated list of contacts"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
    },
)
async def list_contacts(
    org_context: OrgContext,
    db: DBSession,
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(default=None, description="Search by name or email"),
    owner_id: int | None = Query(default=None, description="Filter by owner"),
) -> PaginatedResponse[ContactResponse]:
    params = ContactListParams(
        page=page,
        page_size=page_size,
        search=search,
        owner_id=owner_id,
    )

    service = ContactService(db)
    contacts, total = await service.list_contacts(
        org_context.organization_id,
        params,
        org_context,
    )

    items = [ContactResponse.model_validate(c) for c in contacts]
    return PaginatedResponse.create(items, total, page, page_size)


@router.get(
    "/{contact_id}",
    response_model=ContactResponse,
    summary="Get contact by ID",
    responses={
        200: {"description": "Contact details"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
        404: {"description": "Contact not found"},
    },
)
async def get_contact(
    contact_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> ContactResponse:
    """Get a contact by ID."""
    service = ContactService(db)
    contact = await service.get_contact(contact_id, org_context.organization_id)
    return ContactResponse.model_validate(contact)


@router.post(
    "",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new contact",
    description="""
Create a new contact in the organization.

**Required fields:**
- `name`: Contact name

**Optional fields:**
- `email`: Email address
- `phone`: Phone number

The current user automatically becomes the contact owner.
    """,
    responses={
        201: {"description": "Contact created successfully"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
        422: {"description": "Validation error"},
    },
)
async def create_contact(
    data: ContactCreate,
    org_context: OrgContext,
    db: DBSession,
) -> ContactResponse:
    service = ContactService(db)
    contact = await service.create_contact(
        org_context.organization_id,
        data,
        org_context,
    )
    return ContactResponse.model_validate(contact)


@router.patch(
    "/{contact_id}",
    response_model=ContactResponse,
    summary="Update contact",
    description="""
Update a contact.

**Authorization:**
- Owner, admin, manager: Can update any contact
- Member: Can only update their own contacts
    """,
    responses={
        200: {"description": "Contact updated successfully"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized to update this contact"},
        404: {"description": "Contact not found"},
        422: {"description": "Validation error"},
    },
)
async def update_contact(
    contact_id: int,
    data: ContactUpdate,
    org_context: OrgContext,
    db: DBSession,
) -> ContactResponse:
    service = ContactService(db)
    contact = await service.update_contact(
        contact_id,
        org_context.organization_id,
        data,
        org_context,
    )
    return ContactResponse.model_validate(contact)


@router.delete(
    "/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete contact",
    description="""
Delete a contact.

**Business Rules:**
- Cannot delete contacts with associated deals (returns 409 Conflict)
- Members can only delete their own contacts
    """,
    responses={
        204: {"description": "Contact deleted successfully"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized to delete this contact"},
        404: {"description": "Contact not found"},
        409: {"description": "Contact has associated deals"},
    },
)
async def delete_contact(
    contact_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> None:
    service = ContactService(db)
    await service.delete_contact(
        contact_id,
        org_context.organization_id,
        org_context,
    )
