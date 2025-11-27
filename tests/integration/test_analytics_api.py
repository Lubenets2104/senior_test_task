"""Integration tests for analytics API."""
import pytest
from httpx import AsyncClient


@pytest.fixture
async def user_with_deals(client: AsyncClient) -> dict:
    """Create authenticated user with multiple deals in different states."""
    # Register user
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "analytics.test@example.com",
            "password": "password123",
            "name": "Analytics Test User",
            "organization_name": "Analytics Test Org",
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
        json={"name": "Analytics Contact"},
    )
    contact_id = contact_response.json()["id"]
    
    # Create deals in different states
    deals = []
    
    # New deals
    for i in range(3):
        deal = await client.post(
            "/api/v1/deals",
            headers=headers,
            json={
                "contact_id": contact_id,
                "title": f"New Deal {i}",
                "amount": 1000 * (i + 1),
            },
        )
        deals.append(deal.json())
    
    # In progress deal
    in_progress = await client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "contact_id": contact_id,
            "title": "In Progress Deal",
            "amount": 5000,
        },
    )
    await client.patch(
        f"/api/v1/deals/{in_progress.json()['id']}",
        headers=headers,
        json={"status": "in_progress"},
    )
    deals.append(in_progress.json())
    
    # Won deal
    won = await client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "contact_id": contact_id,
            "title": "Won Deal",
            "amount": 10000,
        },
    )
    await client.patch(
        f"/api/v1/deals/{won.json()['id']}",
        headers=headers,
        json={"status": "won"},
    )
    deals.append(won.json())
    
    # Lost deal
    lost = await client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "contact_id": contact_id,
            "title": "Lost Deal",
            "amount": 3000,
        },
    )
    await client.patch(
        f"/api/v1/deals/{lost.json()['id']}",
        headers=headers,
        json={"status": "lost"},
    )
    deals.append(lost.json())
    
    return {
        "headers": headers,
        "user": data["user"],
        "organization": data["organization"],
        "contact_id": contact_id,
        "deals": deals,
    }


@pytest.mark.asyncio
class TestDealsSummary:
    """Tests for deals summary analytics."""

    async def test_summary_endpoint(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test deals summary endpoint returns correct structure."""
        response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=user_with_deals["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "by_status" in data
        assert "won_avg_amount" in data
        assert "new_deals_last_30_days" in data

    async def test_summary_by_status(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test deals summary has counts by status."""
        response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        by_status = data["by_status"]
        
        # Check all statuses are present
        assert "new" in by_status
        assert "in_progress" in by_status
        assert "won" in by_status
        assert "lost" in by_status
        
        # Check structure
        for status_data in by_status.values():
            assert "count" in status_data
            assert "total_amount" in status_data

    async def test_summary_won_average(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test won deals average is calculated."""
        response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        # We have one won deal with amount 10000
        assert data["won_avg_amount"] == 10000.0

    async def test_summary_new_deals_count(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test new deals in last 30 days count."""
        response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        # We created 6 deals, all within last 30 days
        assert data["new_deals_last_30_days"] >= 6


@pytest.mark.asyncio
class TestDealsFunnel:
    """Tests for deals funnel analytics."""

    async def test_funnel_endpoint(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test deals funnel endpoint returns correct structure."""
        response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=user_with_deals["headers"],
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "stages" in data
        assert isinstance(data["stages"], list)

    async def test_funnel_stages(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test funnel has all stages."""
        response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        stages = {s["stage"] for s in data["stages"]}
        
        assert "qualification" in stages
        assert "proposal" in stages
        assert "negotiation" in stages
        assert "closed" in stages

    async def test_funnel_stage_structure(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test funnel stage data structure."""
        response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        
        for stage in data["stages"]:
            assert "stage" in stage
            assert "count" in stage
            assert "conversion_to_next" in stage

    async def test_funnel_conversion_calculation(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test funnel conversion rates are calculated."""
        response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=user_with_deals["headers"],
        )
        
        data = response.json()
        
        # Last stage should have null conversion
        closed_stage = next(s for s in data["stages"] if s["stage"] == "closed")
        assert closed_stage["conversion_to_next"] is None


@pytest.mark.asyncio
class TestAnalyticsAuthorization:
    """Tests for analytics authorization."""

    async def test_unauthorized_access(self, client: AsyncClient) -> None:
        """Test that unauthorized access is rejected."""
        response = await client.get("/api/v1/analytics/deals/summary")
        assert response.status_code == 401

    async def test_missing_organization(
        self, client: AsyncClient, user_with_deals: dict
    ) -> None:
        """Test that missing organization header is rejected."""
        headers = {
            "Authorization": user_with_deals["headers"]["Authorization"],
        }
        response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=headers,
        )
        assert response.status_code == 403


@pytest.mark.asyncio
class TestEmptyAnalytics:
    """Tests for analytics with no data."""

    async def test_empty_summary(self, client: AsyncClient) -> None:
        """Test summary with no deals."""
        # Register new user with no deals
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "empty.analytics@example.com",
                "password": "password123",
                "name": "Empty User",
                "organization_name": "Empty Org",
            },
        )
        data = response.json()
        headers = {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        }
        
        # Get summary
        summary_response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=headers,
        )
        
        assert summary_response.status_code == 200
        summary = summary_response.json()
        
        # All counts should be 0
        for status_data in summary["by_status"].values():
            assert status_data["count"] == 0
        assert summary["won_avg_amount"] == 0
        assert summary["new_deals_last_30_days"] == 0

    async def test_empty_funnel(self, client: AsyncClient) -> None:
        """Test funnel with no deals."""
        # Register new user with no deals
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "empty.funnel@example.com",
                "password": "password123",
                "name": "Empty Funnel User",
                "organization_name": "Empty Funnel Org",
            },
        )
        data = response.json()
        headers = {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        }
        
        # Get funnel
        funnel_response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=headers,
        )
        
        assert funnel_response.status_code == 200
        funnel = funnel_response.json()
        
        # All stage counts should be 0
        for stage in funnel["stages"]:
            assert stage["count"] == 0
