"""Test configuration and fixtures."""

import pytest
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.config import settings

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False}
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def test_db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client(test_db_session) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""
    async def override_get_db():
        yield test_db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "name": "Test User",
        "password": "Test123!@#"
    }


@pytest.fixture
def sample_admin_data():
    """Sample admin user data for testing."""
    return {
        "email": "admin@example.com",
        "name": "Admin User",
        "password": "Admin123!@#",
        "role": "admin"
    }


@pytest.fixture
def sample_product_data():
    """Sample product data for testing."""
    return {
        "name": "Test Product",
        "description": "This is a test product",
        "price": "99.99",
        "sku": "TEST-001",
        "category": "Electronics",
        "initial_stock": 100
    }


@pytest.fixture
def sample_order_data():
    """Sample order data for testing."""
    return {
        "shipping_address": "123 Test Street, Test City, TS 12345",
        "items": [
            {
                "product_id": "test-product-id",
                "quantity": 2
            }
        ]
    }


@pytest.fixture
async def authenticated_user(client: AsyncClient, sample_user_data):
    """Create and authenticate a user."""
    # Register user
    response = await client.post("/api/v1/auth/register", json=sample_user_data)
    user = response.json()
    
    # Login to get token
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_user_data["email"],
            "password": sample_user_data["password"]
        }
    )
    tokens = login_response.json()
    
    return {
        "user": user,
        "token": tokens["access_token"],
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"}
    }


@pytest.fixture
async def authenticated_admin(client: AsyncClient, sample_admin_data):
    """Create and authenticate an admin user."""
    # Register admin
    response = await client.post("/api/v1/auth/register", json=sample_admin_data)
    admin = response.json()
    
    # Login to get token
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_admin_data["email"],
            "password": sample_admin_data["password"]
        }
    )
    tokens = login_response.json()
    
    return {
        "user": admin,
        "token": tokens["access_token"],
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"}
    }
