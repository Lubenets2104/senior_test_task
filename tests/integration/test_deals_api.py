"""Integration tests for deals API."""
import pytest
from httpx import AsyncClient


@pytest.fixture
async def user_with_contact(client: AsyncClient) -> dict:
    """Create authenticated user with a contact."""
    # Register user
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "deals.test@example.com",
            "password": "password123",
            "name": "Deals Test User",
            "organization_name": "Deals Test Org",
        },
    )
    data = response.json()
    headers = {
        "Authorization": f"Bearer {data['tokens']['access_token']}",
        "X-Organization-Id": str(data["organization"]["id"]),
    }
    
    # Create contact
    contact_response = await client.post(
        "/api/v1/contacts",
        headers=headers,
        json={"name": "Deal Contact", "email": "deal.contact@test.com"},
    )
    
    return {
        "headers": headers,
        "user": data["user"],
        "organization": data["organization"],
        "contact": contact_response.json(),
    }


@pytest.mark.asyncio
class TestDealsCRUD:
    """Tests for deals CRUD operations."""

    async def test_create_deal(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test deal creation."""
        response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "New Project",
                "amount": 15000.50,
                "currency": "EUR",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "New Project"
        assert float(data["amount"]) == 15000.50
        assert data["currency"] == "EUR"
        assert data["status"] == "new"
        assert data["stage"] == "qualification"

    async def test_create_deal_default_values(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test deal creation with default values."""
        response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Default Deal",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert float(data["amount"]) == 0
        assert data["currency"] == "USD"

    async def test_get_deal(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test getting a single deal."""
        # Create deal
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Get Test Deal",
                "amount": 5000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Get deal
        response = await client.get(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
        )
        
        assert response.status_code == 200
        assert response.json()["id"] == deal_id

    async def test_list_deals(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test listing deals."""
        # Create multiple deals
        for i in range(3):
            await client.post(
                "/api/v1/deals",
                headers=user_with_contact["headers"],
                json={
                    "contact_id": user_with_contact["contact"]["id"],
                    "title": f"Deal {i}",
                    "amount": 1000 * (i + 1),
                },
            )
        
        # List deals
        response = await client.get(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 3

    async def test_filter_deals_by_status(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test filtering deals by status."""
        # Create deals and update some statuses
        deal1 = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "New Deal",
                "amount": 1000,
            },
        )
        
        deal2 = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "In Progress Deal",
                "amount": 2000,
            },
        )
        
        # Update deal2 to in_progress
        await client.patch(
            f"/api/v1/deals/{deal2.json()['id']}",
            headers=user_with_contact["headers"],
            json={"status": "in_progress"},
        )
        
        # Filter by status
        response = await client.get(
            "/api/v1/deals?status=new",
            headers=user_with_contact["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(item["status"] == "new" for item in data["items"])

    async def test_filter_deals_by_amount_range(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test filtering deals by amount range."""
        # Create deals with different amounts
        for amount in [500, 1500, 3000, 5000]:
            await client.post(
                "/api/v1/deals",
                headers=user_with_contact["headers"],
                json={
                    "contact_id": user_with_contact["contact"]["id"],
                    "title": f"Deal {amount}",
                    "amount": amount,
                },
            )
        
        # Filter by amount range
        response = await client.get(
            "/api/v1/deals?min_amount=1000&max_amount=4000",
            headers=user_with_contact["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert 1000 <= float(item["amount"]) <= 4000

    async def test_update_deal(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test updating a deal."""
        # Create deal
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Original Title",
                "amount": 1000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Update deal
        response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
            json={"title": "Updated Title", "amount": 2000},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert float(data["amount"]) == 2000

    async def test_delete_deal(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test deleting a deal."""
        # Create deal
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "To Delete",
                "amount": 1000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Delete deal
        response = await client.delete(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
        )
        
        assert response.status_code == 204


@pytest.mark.asyncio
class TestDealBusinessRules:
    """Tests for deal business rules."""

    async def test_stage_forward_transition(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test moving deal stage forward."""
        # Create deal
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Stage Test Deal",
                "amount": 5000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Move through stages
        stages = ["proposal", "negotiation", "closed"]
        for stage in stages:
            response = await client.patch(
                f"/api/v1/deals/{deal_id}",
                headers=user_with_contact["headers"],
                json={"stage": stage},
            )
            assert response.status_code == 200
            assert response.json()["stage"] == stage

    async def test_status_change_creates_activity(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test that status change creates activity record."""
        # Create deal
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Activity Test Deal",
                "amount": 5000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Change status
        await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
            json={"status": "in_progress"},
        )
        
        # Check activities
        activities_response = await client.get(
            f"/api/v1/deals/{deal_id}/activities",
            headers=user_with_contact["headers"],
        )
        
        assert activities_response.status_code == 200
        activities = activities_response.json()
        
        status_changes = [a for a in activities if a["type"] == "status_changed"]
        assert len(status_changes) >= 1

    async def test_contact_must_be_same_organization(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test that deal contact must be from same organization."""
        # Try to create deal with non-existent contact
        response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": 99999,
                "title": "Invalid Contact Deal",
                "amount": 1000,
            },
        )
        
        assert response.status_code == 400

    async def test_won_deal_with_positive_amount(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test winning a deal with positive amount succeeds."""
        # Create deal with positive amount
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Winning Deal",
                "amount": 10000,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Mark as won
        response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
            json={"status": "won"},
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "won"

    async def test_won_deal_with_zero_amount_fails(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test winning a deal with zero amount fails."""
        # Create deal with zero amount
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Zero Amount Deal",
                "amount": 0,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Try to mark as won
        response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
            json={"status": "won"},
        )
        
        assert response.status_code == 400

    async def test_lost_deal_with_zero_amount(
        self, client: AsyncClient, user_with_contact: dict
    ) -> None:
        """Test marking deal as lost with zero amount succeeds."""
        # Create deal with zero amount
        create_response = await client.post(
            "/api/v1/deals",
            headers=user_with_contact["headers"],
            json={
                "contact_id": user_with_contact["contact"]["id"],
                "title": "Lost Deal",
                "amount": 0,
            },
        )
        deal_id = create_response.json()["id"]
        
        # Mark as lost
        response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=user_with_contact["headers"],
            json={"status": "lost"},
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "lost"
