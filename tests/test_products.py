"""Product endpoint tests."""

import pytest
from httpx import AsyncClient


class TestProducts:
    """Test product endpoints."""
    
    async def test_create_product_as_admin(
        self, client: AsyncClient, authenticated_admin, sample_product_data
    ):
        """Test creating a product as admin."""
        response = await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_admin["headers"]
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == sample_product_data["name"]
        assert data["sku"] == sample_product_data["sku"]
        assert "id" in data
    
    async def test_create_product_as_user_forbidden(
        self, client: AsyncClient, authenticated_user, sample_product_data
    ):
        """Test that regular users cannot create products."""
        response = await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_user["headers"]
        )
        
        assert response.status_code == 403
    
    async def test_list_products(
        self, client: AsyncClient, authenticated_admin, sample_product_data
    ):
        """Test listing products."""
        # Create a product first
        await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_admin["headers"]
        )
        
        # List products (no auth required)
        response = await client.get("/api/v1/products")
        
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data
        assert "page" in data
        assert len(data["data"]) > 0
    
    async def test_get_product(
        self, client: AsyncClient, authenticated_admin, sample_product_data
    ):
        """Test getting a product by ID."""
        # Create a product
        create_response = await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_admin["headers"]
        )
        product_id = create_response.json()["id"]
        
        # Get the product
        response = await client.get(f"/api/v1/products/{product_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == product_id
        assert data["name"] == sample_product_data["name"]
    
    async def test_update_product_as_admin(
        self, client: AsyncClient, authenticated_admin, sample_product_data
    ):
        """Test updating a product as admin."""
        # Create a product
        create_response = await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_admin["headers"]
        )
        product_id = create_response.json()["id"]
        
        # Update the product
        update_data = {"name": "Updated Product Name"}
        response = await client.patch(
            f"/api/v1/products/{product_id}",
            json=update_data,
            headers=authenticated_admin["headers"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Product Name"
    
    async def test_delete_product_as_admin(
        self, client: AsyncClient, authenticated_admin, sample_product_data
    ):
        """Test deleting a product as admin."""
        # Create a product
        create_response = await client.post(
            "/api/v1/products",
            json=sample_product_data,
            headers=authenticated_admin["headers"]
        )
        product_id = create_response.json()["id"]
        
        # Delete the product
        response = await client.delete(
            f"/api/v1/products/{product_id}",
            headers=authenticated_admin["headers"]
        )
        
        assert response.status_code == 204
        
        # Verify product is deleted (soft delete)
        get_response = await client.get(f"/api/v1/products/{product_id}")
        assert get_response.status_code == 404
