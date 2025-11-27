"""Integration tests for tasks API."""
import pytest
from datetime import date, timedelta
from httpx import AsyncClient


@pytest.fixture
async def user_with_deal(client: AsyncClient) -> dict:
    """Create authenticated user with a contact and deal."""
    # Register user
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "tasks.test@example.com",
            "password": "password123",
            "name": "Tasks Test User",
            "organization_name": "Tasks Test Org",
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
        json={"name": "Task Contact"},
    )
    
    # Create deal
    deal_response = await client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "contact_id": contact_response.json()["id"],
            "title": "Task Deal",
            "amount": 5000,
        },
    )
    
    return {
        "headers": headers,
        "user": data["user"],
        "organization": data["organization"],
        "contact": contact_response.json(),
        "deal": deal_response.json(),
    }


@pytest.mark.asyncio
class TestTasksCRUD:
    """Tests for tasks CRUD operations."""

    async def test_create_task(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test task creation."""
        response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Call client",
                "description": "Discuss project requirements",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Call client"
        assert data["description"] == "Discuss project requirements"
        assert data["is_done"] is False

    async def test_create_task_with_due_date(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test task creation with due date."""
        future_date = (date.today() + timedelta(days=7)).isoformat()
        
        response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Follow up",
                "due_date": future_date,
            },
        )
        
        assert response.status_code == 201
        assert response.json()["due_date"] == future_date

    async def test_create_task_with_today_due_date(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test task creation with today as due date."""
        today = date.today().isoformat()
        
        response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Urgent task",
                "due_date": today,
            },
        )
        
        assert response.status_code == 201
        assert response.json()["due_date"] == today

    async def test_create_task_past_due_date_fails(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test task creation with past due date fails."""
        past_date = (date.today() - timedelta(days=1)).isoformat()
        
        response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Past task",
                "due_date": past_date,
            },
        )
        
        assert response.status_code == 400

    async def test_get_task(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test getting a single task."""
        # Create task
        create_response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Get Test Task",
            },
        )
        task_id = create_response.json()["id"]
        
        # Get task
        response = await client.get(
            f"/api/v1/tasks/{task_id}",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 200
        assert response.json()["id"] == task_id

    async def test_list_tasks(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test listing tasks."""
        # Create multiple tasks
        for i in range(3):
            await client.post(
                "/api/v1/tasks",
                headers=user_with_deal["headers"],
                json={
                    "deal_id": user_with_deal["deal"]["id"],
                    "title": f"Task {i}",
                },
            )
        
        # List tasks
        response = await client.get(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 200
        assert len(response.json()) >= 3

    async def test_list_tasks_filter_by_deal(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test listing tasks filtered by deal."""
        # Create task
        await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Deal Specific Task",
            },
        )
        
        # Filter by deal
        response = await client.get(
            f"/api/v1/tasks?deal_id={user_with_deal['deal']['id']}",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 200
        tasks = response.json()
        assert all(t["deal_id"] == user_with_deal["deal"]["id"] for t in tasks)

    async def test_list_only_open_tasks(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test listing only open tasks."""
        # Create tasks
        task1 = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Open Task",
            },
        )
        
        task2 = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Done Task",
            },
        )
        
        # Mark task2 as done
        await client.patch(
            f"/api/v1/tasks/{task2.json()['id']}",
            headers=user_with_deal["headers"],
            json={"is_done": True},
        )
        
        # Filter open tasks
        response = await client.get(
            "/api/v1/tasks?only_open=true",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 200
        tasks = response.json()
        assert all(not t["is_done"] for t in tasks)

    async def test_update_task(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test updating a task."""
        # Create task
        create_response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Original Title",
            },
        )
        task_id = create_response.json()["id"]
        
        # Update task
        response = await client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=user_with_deal["headers"],
            json={"title": "Updated Title", "is_done": True},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["is_done"] is True

    async def test_delete_task(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test deleting a task."""
        # Create task
        create_response = await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "To Delete",
            },
        )
        task_id = create_response.json()["id"]
        
        # Delete task
        response = await client.delete(
            f"/api/v1/tasks/{task_id}",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 204


@pytest.mark.asyncio
class TestTaskActivities:
    """Tests for task-related activities."""

    async def test_task_creation_creates_activity(
        self, client: AsyncClient, user_with_deal: dict
    ) -> None:
        """Test that task creation creates activity record."""
        # Create task
        await client.post(
            "/api/v1/tasks",
            headers=user_with_deal["headers"],
            json={
                "deal_id": user_with_deal["deal"]["id"],
                "title": "Activity Test Task",
            },
        )
        
        # Check activities
        response = await client.get(
            f"/api/v1/deals/{user_with_deal['deal']['id']}/activities",
            headers=user_with_deal["headers"],
        )
        
        assert response.status_code == 200
        activities = response.json()
        
        task_activities = [a for a in activities if a["type"] == "task_created"]
        assert len(task_activities) >= 1
        assert "Activity Test Task" in str(task_activities[0]["payload"])
