"""Payment endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.db.models.user import User, UserRole
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.order import Order
from app.schemas.payment import PaymentCreate, PaymentUpdate, PaymentResponse, PaymentStatusUpdate
from app.schemas.common import PaginatedResponse
from app.api.deps import get_current_user, require_role

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[PaymentResponse],
    summary="List payments",
    description="Get list of payments (user's own or all if admin)",
    responses={
        200: {"description": "Payments retrieved successfully"}
    }
)
async def list_payments(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status_filter: Optional[PaymentStatus] = Query(None, alias="status", description="Filter by payment status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List payments with pagination."""
    query = select(Payment)
    
    # Users can only see their own payments unless they're admin
    if current_user.role != UserRole.ADMIN:
        # Get user's order IDs
        orders_result = await db.execute(
            select(Order.id).where(Order.user_id == current_user.id)
        )
        order_ids = orders_result.scalars().all()
        query = query.where(Payment.order_id.in_(order_ids))
    
    # Apply status filter
    if status_filter:
        query = query.where(Payment.status == status_filter)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get paginated payments
    query = query.offset((page - 1) * size).limit(size).order_by(Payment.created_at.desc())
    result = await db.execute(query)
    payments = result.scalars().all()
    
    return PaginatedResponse(
        data=payments,
        total=total or 0,
        page=page,
        size=size,
        pages=(total + size - 1) // size if total else 0
    )


@router.post(
    "",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create payment",
    description="Create a new payment for an order",
    responses={
        201: {"description": "Payment created successfully"},
        400: {"description": "Invalid payment data"},
        404: {"description": "Order not found"},
        409: {"description": "Payment already exists for this order"}
    }
)
async def create_payment(
    payment_data: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new payment for an order."""
    # Check if order exists
    order_result = await db.execute(
        select(Order).where(Order.id == payment_data.order_id)
    )
    order = order_result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Users can only create payments for their own orders unless they're admin
    if order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create payment for this order"
        )
    
    # Check if payment already exists for this order
    existing_payment_result = await db.execute(
        select(Payment).where(Payment.order_id == payment_data.order_id)
    )
    existing_payment = existing_payment_result.scalar_one_or_none()
    
    if existing_payment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Payment already exists for this order"
        )
    
    # Validate payment amount matches order total
    if payment_data.amount != order.total_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment amount does not match order total"
        )
    
    # Create payment
    payment = Payment(
        order_id=payment_data.order_id,
        amount=payment_data.amount,
        method=payment_data.method,
        payment_details=payment_data.payment_details,
        status=PaymentStatus.PENDING
    )
    
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    
    return payment


@router.get(
    "/{payment_id}",
    response_model=PaymentResponse,
    summary="Get payment",
    description="Get payment by ID",
    responses={
        200: {"description": "Payment retrieved successfully"},
        404: {"description": "Payment not found"},
        403: {"description": "Not authorized"}
    }
)
async def get_payment(
    payment_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment by ID."""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    payment = result.scalar_one_or_none()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    # Check authorization
    order_result = await db.execute(
        select(Order).where(Order.id == payment.order_id)
    )
    order = order_result.scalar_one_or_none()
    
    if order and order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this payment"
        )
    
    return payment


@router.get(
    "/order/{order_id}",
    response_model=PaymentResponse,
    summary="Get payment by order",
    description="Get payment for a specific order",
    responses={
        200: {"description": "Payment retrieved successfully"},
        404: {"description": "Payment not found"},
        403: {"description": "Not authorized"}
    }
)
async def get_payment_by_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment by order ID."""
    # Check order authorization
    order_result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = order_result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this payment"
        )
    
    # Get payment
    payment_result = await db.execute(
        select(Payment).where(Payment.order_id == order_id)
    )
    payment = payment_result.scalar_one_or_none()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found for this order"
        )
    
    return payment


@router.patch(
    "/{payment_id}/status",
    response_model=PaymentResponse,
    summary="Update payment status",
    description="Update payment status (admin only)",
    responses={
        200: {"description": "Payment status updated successfully"},
        404: {"description": "Payment not found"}
    }
)
async def update_payment_status(
    payment_id: str,
    status_update: PaymentStatusUpdate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update payment status (admin only)."""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    payment = result.scalar_one_or_none()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    payment.status = status_update.status
    
    if status_update.transaction_id:
        payment.transaction_id = status_update.transaction_id
    
    await db.commit()
    await db.refresh(payment)
    
    return payment


@router.patch(
    "/{payment_id}",
    response_model=PaymentResponse,
    summary="Update payment",
    description="Update payment information (admin only)",
    responses={
        200: {"description": "Payment updated successfully"},
        404: {"description": "Payment not found"}
    }
)
async def update_payment(
    payment_id: str,
    payment_update: PaymentUpdate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update payment information (admin only)."""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    payment = result.scalar_one_or_none()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    # Update fields
    update_data = payment_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(payment, field, value)
    
    await db.commit()
    await db.refresh(payment)
    
    return payment
