"""Integration tests for contacts API."""
import pytest
from httpx import AsyncClient


@pytest.fixture
async def authenticated_user(client: AsyncClient) -> dict:
    """Create and return authenticated user with headers."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "contacts.test@example.com",
            "password": "password123",
            "name": "Contacts Test User",
            "organization_name": "Contacts Test Org",
        },
    )
    data = response.json()
    return {
        "headers": {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        },
        "user": data["user"],
        "organization": data["organization"],
    }


@pytest.mark.asyncio
class TestContactsCRUD:
    """Tests for contacts CRUD operations."""

    async def test_create_contact(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test contact creation."""
        response = await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={
                "name": "John Doe",
                "email": "john@example.com",
                "phone": "+1234567890",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "John Doe"
        assert data["email"] == "john@example.com"
        assert data["phone"] == "+1234567890"
        assert data["organization_id"] == authenticated_user["organization"]["id"]

    async def test_create_contact_minimal(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test contact creation with minimal data."""
        response = await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "Minimal Contact"},
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Minimal Contact"
        assert data["email"] is None
        assert data["phone"] is None

    async def test_get_contact(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test getting a single contact."""
        # Create contact
        create_response = await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "Get Test Contact"},
        )
        contact_id = create_response.json()["id"]
        
        # Get contact
        response = await client.get(
            f"/api/v1/contacts/{contact_id}",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 200
        assert response.json()["id"] == contact_id

    async def test_get_nonexistent_contact(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test getting a nonexistent contact returns 404."""
        response = await client.get(
            "/api/v1/contacts/99999",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 404

    async def test_list_contacts(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test listing contacts."""
        # Create multiple contacts
        for i in range(3):
            await client.post(
                "/api/v1/contacts",
                headers=authenticated_user["headers"],
                json={"name": f"Contact {i}"},
            )
        
        # List contacts
        response = await client.get(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 3

    async def test_list_contacts_with_search(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test listing contacts with search filter."""
        # Create contacts
        await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "Alice Smith", "email": "alice@test.com"},
        )
        await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "Bob Jones", "email": "bob@test.com"},
        )
        
        # Search for Alice
        response = await client.get(
            "/api/v1/contacts?search=alice",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any("Alice" in item["name"] for item in data["items"])

    async def test_update_contact(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test updating a contact."""
        # Create contact
        create_response = await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "Original Name"},
        )
        contact_id = create_response.json()["id"]
        
        # Update contact
        response = await client.patch(
            f"/api/v1/contacts/{contact_id}",
            headers=authenticated_user["headers"],
            json={"name": "Updated Name", "email": "updated@test.com"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["email"] == "updated@test.com"

    async def test_delete_contact(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test deleting a contact."""
        # Create contact
        create_response = await client.post(
            "/api/v1/contacts",
            headers=authenticated_user["headers"],
            json={"name": "To Delete"},
        )
        contact_id = create_response.json()["id"]
        
        # Delete contact
        response = await client.delete(
            f"/api/v1/contacts/{contact_id}",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 204
        
        # Verify deleted
        get_response = await client.get(
            f"/api/v1/contacts/{contact_id}",
            headers=authenticated_user["headers"],
        )
        assert get_response.status_code == 404

    async def test_pagination(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test contacts pagination."""
        # Create 15 contacts
        for i in range(15):
            await client.post(
                "/api/v1/contacts",
                headers=authenticated_user["headers"],
                json={"name": f"Paginated Contact {i}"},
            )
        
        # Get first page
        response = await client.get(
            "/api/v1/contacts?page=1&page_size=5",
            headers=authenticated_user["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 5
        assert data["page"] == 1
        assert data["page_size"] == 5
        assert data["pages"] >= 3


@pytest.mark.asyncio
class TestContactsAuthorization:
    """Tests for contacts authorization."""

    async def test_unauthorized_access(self, client: AsyncClient) -> None:
        """Test that unauthorized access is rejected."""
        response = await client.get("/api/v1/contacts")
        assert response.status_code == 401

    async def test_missing_organization_header(
        self, client: AsyncClient, authenticated_user: dict
    ) -> None:
        """Test that missing organization header is rejected."""
        headers = {"Authorization": authenticated_user["headers"]["Authorization"]}
        response = await client.get("/api/v1/contacts", headers=headers)
        assert response.status_code == 403
