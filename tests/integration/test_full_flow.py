"""Integration tests for full user flow."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestFullUserFlow:
    """Integration tests for complete user workflow."""

    async def test_full_crm_workflow(self, client: AsyncClient) -> None:
        """
        Test complete CRM workflow:
        1. Register user with organization
        2. Create contact
        3. Create deal
        4. Create task
        5. Update deal status
        6. Check analytics
        """
        # Step 1: Register user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "owner@company.com",
                "password": "securepassword123",
                "name": "Company Owner",
                "organization_name": "Test Company",
            },
        )
        assert register_response.status_code == 201
        
        data = register_response.json()
        access_token = data["tokens"]["access_token"]
        org_id = data["organization"]["id"]
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Organization-Id": str(org_id),
        }
        
        # Step 2: Create contact
        contact_response = await client.post(
            "/api/v1/contacts",
            headers=headers,
            json={
                "name": "John Doe",
                "email": "john@client.com",
                "phone": "+1234567890",
            },
        )
        assert contact_response.status_code == 201
        contact = contact_response.json()
        contact_id = contact["id"]
        
        # Step 3: Create deal
        deal_response = await client.post(
            "/api/v1/deals",
            headers=headers,
            json={
                "contact_id": contact_id,
                "title": "New Website Project",
                "amount": 10000.00,
                "currency": "USD",
            },
        )
        assert deal_response.status_code == 201
        deal = deal_response.json()
        deal_id = deal["id"]
        
        assert deal["status"] == "new"
        assert deal["stage"] == "qualification"
        
        # Step 4: Create task
        task_response = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "deal_id": deal_id,
                "title": "Initial call with client",
                "description": "Discuss project requirements",
            },
        )
        assert task_response.status_code == 201
        task = task_response.json()
        assert task["is_done"] is False
        
        # Step 5: Update deal - move through stages
        # Move to proposal stage
        update_response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=headers,
            json={"stage": "proposal"},
        )
        assert update_response.status_code == 200
        
        # Move to negotiation stage
        update_response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=headers,
            json={"stage": "negotiation"},
        )
        assert update_response.status_code == 200
        
        # Win the deal
        update_response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=headers,
            json={
                "status": "won",
                "stage": "closed",
            },
        )
        assert update_response.status_code == 200
        updated_deal = update_response.json()
        assert updated_deal["status"] == "won"
        assert updated_deal["stage"] == "closed"
        
        # Step 6: Check activity timeline
        activities_response = await client.get(
            f"/api/v1/deals/{deal_id}/activities",
            headers=headers,
        )
        assert activities_response.status_code == 200
        activities = activities_response.json()
        
        # Should have activities for stage changes and status change
        assert len(activities) >= 3  # At least task_created, stage changes, status change
        
        # Step 7: Check analytics
        summary_response = await client.get(
            "/api/v1/analytics/deals/summary",
            headers=headers,
        )
        assert summary_response.status_code == 200
        summary = summary_response.json()
        assert "by_status" in summary
        assert summary["by_status"]["won"]["count"] == 1
        
        funnel_response = await client.get(
            "/api/v1/analytics/deals/funnel",
            headers=headers,
        )
        assert funnel_response.status_code == 200
        funnel = funnel_response.json()
        assert "stages" in funnel

    async def test_member_role_restrictions(self, client: AsyncClient) -> None:
        """Test that members can only modify their own resources."""
        # Register owner
        owner_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "owner@test.com",
                "password": "ownerpassword123",
                "name": "Owner",
                "organization_name": "Restricted Org",
            },
        )
        owner_data = owner_response.json()
        owner_token = owner_data["tokens"]["access_token"]
        org_id = owner_data["organization"]["id"]
        
        owner_headers = {
            "Authorization": f"Bearer {owner_token}",
            "X-Organization-Id": str(org_id),
        }
        
        # Owner creates a contact
        contact_response = await client.post(
            "/api/v1/contacts",
            headers=owner_headers,
            json={
                "name": "Owner Contact",
                "email": "owner.contact@test.com",
            },
        )
        owner_contact_id = contact_response.json()["id"]
        
        # Register member
        member_register = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "member@test.com",
                "password": "memberpassword123",
                "name": "Member",
                "organization_name": "Member Org",  # This creates their own org
            },
        )
        member_token = member_register.json()["tokens"]["access_token"]
        
        # Owner adds member to organization
        await client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=owner_headers,
            json={
                "email": "member@test.com",
                "role": "member",
            },
        )
        
        member_headers = {
            "Authorization": f"Bearer {member_token}",
            "X-Organization-Id": str(org_id),
        }
        
        # Member tries to update owner's contact - should fail
        update_response = await client.patch(
            f"/api/v1/contacts/{owner_contact_id}",
            headers=member_headers,
            json={"name": "Hacked Name"},
        )
        assert update_response.status_code == 403

    async def test_cannot_delete_contact_with_deals(self, client: AsyncClient) -> None:
        """Test that contacts with deals cannot be deleted."""
        # Register and setup
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "delete.test@test.com",
                "password": "password123",
                "name": "Delete Test",
                "organization_name": "Delete Test Org",
            },
        )
        data = register_response.json()
        headers = {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        }
        
        # Create contact
        contact_response = await client.post(
            "/api/v1/contacts",
            headers=headers,
            json={"name": "Contact With Deal"},
        )
        contact_id = contact_response.json()["id"]
        
        # Create deal for contact
        await client.post(
            "/api/v1/deals",
            headers=headers,
            json={
                "contact_id": contact_id,
                "title": "Blocking Deal",
                "amount": 1000,
            },
        )
        
        # Try to delete contact - should fail
        delete_response = await client.delete(
            f"/api/v1/contacts/{contact_id}",
            headers=headers,
        )
        assert delete_response.status_code == 409

    async def test_won_deal_requires_positive_amount(self, client: AsyncClient) -> None:
        """Test that won deals must have positive amount."""
        # Setup
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "won.test@test.com",
                "password": "password123",
                "name": "Won Test",
                "organization_name": "Won Test Org",
            },
        )
        data = register_response.json()
        headers = {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        }
        
        # Create contact and deal with zero amount
        contact_response = await client.post(
            "/api/v1/contacts",
            headers=headers,
            json={"name": "Zero Amount Contact"},
        )
        contact_id = contact_response.json()["id"]
        
        deal_response = await client.post(
            "/api/v1/deals",
            headers=headers,
            json={
                "contact_id": contact_id,
                "title": "Zero Amount Deal",
                "amount": 0,
            },
        )
        deal_id = deal_response.json()["id"]
        
        # Try to mark as won - should fail
        won_response = await client.patch(
            f"/api/v1/deals/{deal_id}",
            headers=headers,
            json={"status": "won"},
        )
        assert won_response.status_code == 400

    async def test_task_due_date_validation(self, client: AsyncClient) -> None:
        """Test that tasks cannot have due date in the past."""
        from datetime import date, timedelta
        
        # Setup
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "task.test@test.com",
                "password": "password123",
                "name": "Task Test",
                "organization_name": "Task Test Org",
            },
        )
        data = register_response.json()
        headers = {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        }
        
        # Create contact and deal
        contact_response = await client.post(
            "/api/v1/contacts",
            headers=headers,
            json={"name": "Task Contact"},
        )
        contact_id = contact_response.json()["id"]
        
        deal_response = await client.post(
            "/api/v1/deals",
            headers=headers,
            json={
                "contact_id": contact_id,
                "title": "Task Deal",
                "amount": 1000,
            },
        )
        deal_id = deal_response.json()["id"]
        
        # Try to create task with past due date
        past_date = (date.today() - timedelta(days=1)).isoformat()
        task_response = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "deal_id": deal_id,
                "title": "Past Task",
                "due_date": past_date,
            },
        )
        assert task_response.status_code == 400
