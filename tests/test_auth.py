"""Authentication endpoint tests."""

import pytest
from httpx import AsyncClient


class TestAuth:
    """Test authentication endpoints."""
    
    async def test_register_user(self, client: AsyncClient, sample_user_data):
        """Test user registration."""
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == sample_user_data["email"]
        assert data["name"] == sample_user_data["name"]
        assert "id" in data
        assert "password" not in data
    
    async def test_register_duplicate_email(self, client: AsyncClient, sample_user_data):
        """Test registering with duplicate email returns 409."""
        # Register first user
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Try to register again with same email
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        assert response.status_code == 409
    
    async def test_register_invalid_password(self, client: AsyncClient):
        """Test registration with weak password fails."""
        user_data = {
            "email": "test@example.com",
            "name": "Test User",
            "password": "weak"  # Too weak
        }
        response = await client.post("/api/v1/auth/register", json=user_data)
        assert response.status_code == 422
    
    async def test_login_success(self, client: AsyncClient, sample_user_data):
        """Test successful login."""
        # Register user first
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Login
        login_data = {
            "email": sample_user_data["email"],
            "password": sample_user_data["password"]
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_login_invalid_credentials(self, client: AsyncClient, sample_user_data):
        """Test login with invalid credentials."""
        # Register user
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Try to login with wrong password
        login_data = {
            "email": sample_user_data["email"],
            "password": "WrongPassword123!"
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code == 401
    
    async def test_get_current_user(self, client: AsyncClient, authenticated_user):
        """Test getting current user information."""
        response = await client.get(
            "/api/v1/auth/me",
            headers=authenticated_user["headers"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == authenticated_user["user"]["id"]
        assert data["email"] == authenticated_user["user"]["email"]
    
    async def test_get_current_user_unauthorized(self, client: AsyncClient):
        """Test getting current user without authentication."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 403
