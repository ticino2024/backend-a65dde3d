"""Inventory schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class InventoryBase(BaseModel):
    """Inventory base schema."""
    quantity: int = Field(..., ge=0, description="Total quantity")
    low_stock_threshold: int = Field(10, ge=0, description="Low stock threshold")


class InventoryCreate(InventoryBase):
    """Inventory creation schema."""
    product_id: str = Field(..., description="Product ID")


class InventoryUpdate(BaseModel):
    """Inventory update schema."""
    quantity: Optional[int] = Field(None, ge=0, description="Total quantity")
    low_stock_threshold: Optional[int] = Field(None, ge=0, description="Low stock threshold")
    is_available: Optional[bool] = Field(None, description="Availability status")


class InventoryAdjust(BaseModel):
    """Inventory adjustment schema."""
    quantity_change: int = Field(..., description="Quantity change (positive or negative)")
    reason: Optional[str] = Field(None, max_length=500, description="Adjustment reason")


class InventoryResponse(InventoryBase):
    """Inventory response schema."""
    id: str = Field(..., description="Inventory ID")
    product_id: str = Field(..., description="Product ID")
    reserved_quantity: int = Field(..., description="Reserved quantity")
    available_quantity: int = Field(..., description="Available quantity")
    is_available: bool = Field(..., description="Availability status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    class Config:
        from_attributes = True
