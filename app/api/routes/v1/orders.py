"""Order endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from decimal import Decimal

from app.db.session import get_db
from app.db.models.user import User, UserRole
from app.db.models.order import Order, OrderItem, OrderStatus
from app.db.models.product import Product
from app.db.models.inventory import Inventory
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse, OrderStatusUpdate
from app.schemas.common import PaginatedResponse
from app.api.deps import get_current_user, require_role

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[OrderResponse],
    summary="List orders",
    description="Get list of orders (user's own or all if admin)",
    responses={
        200: {"description": "Orders retrieved successfully"}
    }
)
async def list_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status_filter: Optional[OrderStatus] = Query(None, alias="status", description="Filter by order status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List orders with pagination."""
    query = select(Order).options(selectinload(Order.items))
    
    # Users can only see their own orders unless they're admin
    if current_user.role != UserRole.ADMIN:
        query = query.where(Order.user_id == current_user.id)
    
    # Apply status filter
    if status_filter:
        query = query.where(Order.status == status_filter)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get paginated orders
    query = query.offset((page - 1) * size).limit(size).order_by(Order.created_at.desc())
    result = await db.execute(query)
    orders = result.scalars().all()
    
    return PaginatedResponse(
        data=orders,
        total=total or 0,
        page=page,
        size=size,
        pages=(total + size - 1) // size if total else 0
    )


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create order",
    description="Create a new order",
    responses={
        201: {"description": "Order created successfully"},
        400: {"description": "Invalid order data or insufficient stock"}
    }
)
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new order."""
    # Validate products and calculate total
    total_amount = Decimal("0.00")
    order_items_data = []
    
    for item in order_data.items:
        # Get product
        product_result = await db.execute(
            select(Product).where(Product.id == item.product_id, Product.is_active == True)
        )
        product = product_result.scalar_one_or_none()
        
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product {item.product_id} not found"
            )
        
        # Check inventory
        inventory_result = await db.execute(
            select(Inventory).where(Inventory.product_id == product.id)
        )
        inventory = inventory_result.scalar_one_or_none()
        
        if not inventory or inventory.available_quantity < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for product {product.name}"
            )
        
        # Calculate subtotal
        subtotal = product.price * item.quantity
        total_amount += subtotal
        
        order_items_data.append({
            "product_id": product.id,
            "quantity": item.quantity,
            "price": product.price,
            "subtotal": subtotal
        })
        
        # Reserve inventory
        inventory.reserved_quantity += item.quantity
    
    # Create order
    order = Order(
        user_id=current_user.id,
        total_amount=total_amount,
        shipping_address=order_data.shipping_address,
        notes=order_data.notes,
        status=OrderStatus.PENDING
    )
    
    db.add(order)
    await db.flush()
    
    # Create order items
    for item_data in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            **item_data
        )
        db.add(order_item)
    
    await db.commit()
    await db.refresh(order)
    
    # Load items relationship
    await db.refresh(order, ["items"])
    
    return order


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Get order",
    description="Get order by ID",
    responses={
        200: {"description": "Order retrieved successfully"},
        404: {"description": "Order not found"},
        403: {"description": "Not authorized"}
    }
)
async def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get order by ID."""
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Users can only view their own orders unless they're admin
    if order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this order"
        )
    
    return order


@router.patch(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Update order",
    description="Update order information",
    responses={
        200: {"description": "Order updated successfully"},
        404: {"description": "Order not found"},
        403: {"description": "Not authorized"}
    }
)
async def update_order(
    order_id: str,
    order_update: OrderUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update order information."""
    result = await db.execute(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Users can only update their own pending orders, admins can update any order
    if current_user.role != UserRole.ADMIN:
        if order.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this order"
            )
        if order.status != OrderStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only update pending orders"
            )
    
    # Update fields
    update_data = order_update.dict(exclude_unset=True)
    
    # Only admins can update status and tracking number
    if current_user.role != UserRole.ADMIN:
        update_data.pop("status", None)
        update_data.pop("tracking_number", None)
    
    for field, value in update_data.items():
        setattr(order, field, value)
    
    await db.commit()
    await db.refresh(order)
    
    return order


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Update order status",
    description="Update order status (admin only)",
    responses={
        200: {"description": "Order status updated successfully"},
        404: {"description": "Order not found"}
    }
)
async def update_order_status(
    order_id: str,
    status_update: OrderStatusUpdate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update order status (admin only)."""
    result = await db.execute(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    old_status = order.status
    order.status = status_update.status
    
    if status_update.tracking_number:
        order.tracking_number = status_update.tracking_number
    
    # If order is cancelled, release reserved inventory
    if status_update.status == OrderStatus.CANCELLED and old_status != OrderStatus.CANCELLED:
        for item in order.items:
            inventory_result = await db.execute(
                select(Inventory).where(Inventory.product_id == item.product_id)
            )
            inventory = inventory_result.scalar_one_or_none()
            if inventory:
                inventory.reserved_quantity = max(0, inventory.reserved_quantity - item.quantity)
    
    # If order is delivered, convert reserved to actual deduction
    if status_update.status == OrderStatus.DELIVERED and old_status != OrderStatus.DELIVERED:
        for item in order.items:
            inventory_result = await db.execute(
                select(Inventory).where(Inventory.product_id == item.product_id)
            )
            inventory = inventory_result.scalar_one_or_none()
            if inventory:
                inventory.quantity -= item.quantity
                inventory.reserved_quantity = max(0, inventory.reserved_quantity - item.quantity)
    
    await db.commit()
    await db.refresh(order)
    
    return order


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel order",
    description="Cancel an order",
    responses={
        204: {"description": "Order cancelled successfully"},
        404: {"description": "Order not found"},
        400: {"description": "Cannot cancel order"}
    }
)
async def cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel an order."""
    result = await db.execute(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Users can only cancel their own orders unless they're admin
    if order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel this order"
        )
    
    # Can only cancel pending or processing orders
    if order.status not in [OrderStatus.PENDING, OrderStatus.PROCESSING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel order in current status"
        )
    
    # Update status to cancelled
    order.status = OrderStatus.CANCELLED
    
    # Release reserved inventory
    for item in order.items:
        inventory_result = await db.execute(
            select(Inventory).where(Inventory.product_id == item.product_id)
        )
        inventory = inventory_result.scalar_one_or_none()
        if inventory:
            inventory.reserved_quantity = max(0, inventory.reserved_quantity - item.quantity)
    
    await db.commit()
