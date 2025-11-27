"""Pytest configuration and fixtures."""
import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app

# Test database URL (use separate test database)
TEST_DATABASE_URL = settings.database_url.replace("mini_crm", "mini_crm_test")

# Create engine with NullPool for testing (avoids connection issues)
engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for the test session."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create database session for each test with clean tables."""
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Provide session
    async with async_session_maker() as session:
        yield session
        # Rollback any uncommitted changes
        await session.rollback()

    # Drop all tables after test
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database override."""

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Helper to create auth headers (placeholder)."""
    return {"Authorization": "Bearer test_token"}


# ============== Helper Fixtures ==============

@pytest_asyncio.fixture
async def registered_user(client: AsyncClient) -> dict[str, Any]:
    """Create and return a registered user with tokens."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test.user@example.com",
            "password": "securepassword123",
            "name": "Test User",
            "organization_name": "Test Organization",
        },
    )
    data = response.json()
    return {
        "user": data["user"],
        "organization": data["organization"],
        "tokens": data["tokens"],
        "headers": {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        },
    }


@pytest_asyncio.fixture
async def authenticated_user(client: AsyncClient) -> dict[str, Any]:
    """Alias for registered_user fixture."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "auth.user@example.com",
            "password": "password123",
            "name": "Auth User",
            "organization_name": "Auth Org",
        },
    )
    data = response.json()
    return {
        "user": data["user"],
        "organization": data["organization"],
        "tokens": data["tokens"],
        "headers": {
            "Authorization": f"Bearer {data['tokens']['access_token']}",
            "X-Organization-Id": str(data["organization"]["id"]),
        },
    }
