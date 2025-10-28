"""Health check endpoint tests."""

import pytest
from httpx import AsyncClient


class TestHealth:
    """Test health check endpoints."""
    
    async def test_health_check(self, client: AsyncClient):
        """Test API health check."""
        response = await client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "API is healthy"
    
    async def test_db_health_check(self, client: AsyncClient):
        """Test database health check."""
        response = await client.get("/api/v1/health/db")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
