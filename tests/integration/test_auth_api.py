"""Integration tests for authentication API."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAuthRegister:
    """Tests for user registration endpoint."""

    async def test_register_success(self, client: AsyncClient) -> None:
        """Test successful user registration."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "securepassword123",
                "name": "Test User",
                "organization_name": "Test Org",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert "user" in data
        assert "organization" in data
        assert "tokens" in data
        
        assert data["user"]["email"] == "test@example.com"
        assert data["user"]["name"] == "Test User"
        assert data["organization"]["name"] == "Test Org"
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

    async def test_register_duplicate_email(self, client: AsyncClient) -> None:
        """Test registration with duplicate email fails."""
        # First registration
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": "duplicate@example.com",
                "password": "password123",
                "name": "First User",
                "organization_name": "First Org",
            },
        )
        
        # Second registration with same email
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "duplicate@example.com",
                "password": "password456",
                "name": "Second User",
                "organization_name": "Second Org",
            },
        )
        
        assert response.status_code == 409
        data = response.json()
        assert "error" in data

    async def test_register_invalid_email(self, client: AsyncClient) -> None:
        """Test registration with invalid email fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "password123",
                "name": "Test User",
                "organization_name": "Test Org",
            },
        )
        
        assert response.status_code == 422

    async def test_register_short_password(self, client: AsyncClient) -> None:
        """Test registration with short password fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "short",
                "name": "Test User",
                "organization_name": "Test Org",
            },
        )
        
        assert response.status_code == 422


@pytest.mark.asyncio
class TestAuthLogin:
    """Tests for user login endpoint."""

    async def test_login_success(self, client: AsyncClient) -> None:
        """Test successful login."""
        # First register
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": "login@example.com",
                "password": "password123",
                "name": "Login User",
                "organization_name": "Login Org",
            },
        )
        
        # Then login
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "login@example.com",
                "password": "password123",
            },
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient) -> None:
        """Test login with wrong password fails."""
        # First register
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrongpass@example.com",
                "password": "correctpassword",
                "name": "Test User",
                "organization_name": "Test Org",
            },
        )
        
        # Try to login with wrong password
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "wrongpass@example.com",
                "password": "wrongpassword",
            },
        )
        
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient) -> None:
        """Test login with nonexistent user fails."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "anypassword",
            },
        )
        
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthRefresh:
    """Tests for token refresh endpoint."""

    async def test_refresh_success(self, client: AsyncClient) -> None:
        """Test successful token refresh."""
        # Register and get tokens
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "refresh@example.com",
                "password": "password123",
                "name": "Refresh User",
                "organization_name": "Refresh Org",
            },
        )
        
        tokens = register_response.json()["tokens"]
        
        # Refresh tokens
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_refresh_invalid_token(self, client: AsyncClient) -> None:
        """Test refresh with invalid token fails."""
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.here"},
        )
        
        assert response.status_code == 401
