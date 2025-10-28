"""Product schemas."""

from datetime import datetime
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field, validator


class ProductBase(BaseModel):
    """Product base schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    price: Decimal = Field(..., gt=0, description="Product price")
    sku: str = Field(..., min_length=1, max_length=100, description="Product SKU")
    category: Optional[str] = Field(None, max_length=100, description="Product category")
    image_url: Optional[str] = Field(None, max_length=500, description="Product image URL")
    
    @validator('price')
    def validate_price(cls, v):
        """Validate price has max 2 decimal places."""
        if v.as_tuple().exponent < -2:
            raise ValueError('Price must have at most 2 decimal places')
        return v


class ProductCreate(ProductBase):
    """Product creation schema."""
    initial_stock: int = Field(0, ge=0, description="Initial stock quantity")


class ProductUpdate(BaseModel):
    """Product update schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    price: Optional[Decimal] = Field(None, gt=0, description="Product price")
    category: Optional[str] = Field(None, max_length=100, description="Product category")
    image_url: Optional[str] = Field(None, max_length=500, description="Product image URL")
    is_active: Optional[bool] = Field(None, description="Product active status")
    
    @validator('price')
    def validate_price(cls, v):
        """Validate price has max 2 decimal places."""
        if v and v.as_tuple().exponent < -2:
            raise ValueError('Price must have at most 2 decimal places')
        return v


class ProductResponse(ProductBase):
    """Product response schema."""
    id: str = Field(..., description="Product ID")
    is_active: bool = Field(..., description="Product active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    class Config:
        from_attributes = True


class ProductWithInventory(ProductResponse):
    """Product with inventory information."""
    stock_quantity: int = Field(..., description="Available stock quantity")
    low_stock_threshold: int = Field(..., description="Low stock threshold")
    is_in_stock: bool = Field(..., description="In stock status")
