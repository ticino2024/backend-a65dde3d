"""Order schemas."""

from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field, validator

from app.db.models.order import OrderStatus


class OrderItemBase(BaseModel):
    """Order item base schema."""
    product_id: str = Field(..., description="Product ID")
    quantity: int = Field(..., gt=0, description="Quantity")


class OrderItemCreate(OrderItemBase):
    """Order item creation schema."""
    pass


class OrderItemResponse(OrderItemBase):
    """Order item response schema."""
    id: str = Field(..., description="Order item ID")
    order_id: str = Field(..., description="Order ID")
    price: Decimal = Field(..., description="Price at time of order")
    subtotal: Decimal = Field(..., description="Subtotal amount")
    created_at: datetime = Field(..., description="Creation timestamp")
    
    class Config:
        from_attributes = True


class OrderBase(BaseModel):
    """Order base schema."""
    shipping_address: str = Field(..., min_length=10, max_length=500, description="Shipping address")
    notes: Optional[str] = Field(None, max_length=1000, description="Order notes")


class OrderCreate(OrderBase):
    """Order creation schema."""
    items: List[OrderItemCreate] = Field(..., min_items=1, description="Order items")
    
    @validator('items')
    def validate_items(cls, v):
        """Validate items list is not empty."""
        if not v:
            raise ValueError('Order must contain at least one item')
        return v


class OrderUpdate(BaseModel):
    """Order update schema."""
    status: Optional[OrderStatus] = Field(None, description="Order status")
    shipping_address: Optional[str] = Field(None, min_length=10, max_length=500, description="Shipping address")
    tracking_number: Optional[str] = Field(None, max_length=100, description="Tracking number")
    notes: Optional[str] = Field(None, max_length=1000, description="Order notes")


class OrderResponse(OrderBase):
    """Order response schema."""
    id: str = Field(..., description="Order ID")
    user_id: str = Field(..., description="User ID")
    status: OrderStatus = Field(..., description="Order status")
    total_amount: Decimal = Field(..., description="Total amount")
    tracking_number: Optional[str] = Field(None, description="Tracking number")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    items: List[OrderItemResponse] = Field([], description="Order items")
    
    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    """Order status update schema."""
    status: OrderStatus = Field(..., description="New order status")
    tracking_number: Optional[str] = Field(None, max_length=100, description="Tracking number")
