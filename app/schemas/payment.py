"""Payment schemas."""

from datetime import datetime
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field

from app.db.models.payment import PaymentStatus, PaymentMethod


class PaymentBase(BaseModel):
    """Payment base schema."""
    amount: Decimal = Field(..., gt=0, description="Payment amount")
    method: PaymentMethod = Field(..., description="Payment method")


class PaymentCreate(PaymentBase):
    """Payment creation schema."""
    order_id: str = Field(..., description="Order ID")
    payment_details: Optional[str] = Field(None, max_length=1000, description="Payment details")


class PaymentUpdate(BaseModel):
    """Payment update schema."""
    status: Optional[PaymentStatus] = Field(None, description="Payment status")
    transaction_id: Optional[str] = Field(None, max_length=255, description="Transaction ID")
    payment_details: Optional[str] = Field(None, max_length=1000, description="Payment details")


class PaymentResponse(PaymentBase):
    """Payment response schema."""
    id: str = Field(..., description="Payment ID")
    order_id: str = Field(..., description="Order ID")
    status: PaymentStatus = Field(..., description="Payment status")
    transaction_id: Optional[str] = Field(None, description="Transaction ID")
    payment_details: Optional[str] = Field(None, description="Payment details")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    class Config:
        from_attributes = True


class PaymentStatusUpdate(BaseModel):
    """Payment status update schema."""
    status: PaymentStatus = Field(..., description="New payment status")
    transaction_id: Optional[str] = Field(None, max_length=255, description="Transaction ID")
