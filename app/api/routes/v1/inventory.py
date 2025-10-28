"""Inventory endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.db.models.user import User, UserRole
from app.db.models.inventory import Inventory
from app.db.models.product import Product
from app.schemas.inventory import InventoryCreate, InventoryUpdate, InventoryResponse, InventoryAdjust
from app.schemas.common import PaginatedResponse
from app.api.deps import get_current_user, require_role

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[InventoryResponse],
    summary="List inventory",
    description="Get list of inventory items (admin only)",
    responses={
        200: {"description": "Inventory items retrieved successfully"}
    }
)
async def list_inventory(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    low_stock_only: bool = Query(False, description="Show only low stock items"),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """List inventory items with pagination (admin only)."""
    query = select(Inventory)
    
    # Filter for low stock items
    if low_stock_only:
        query = query.where(Inventory.quantity <= Inventory.low_stock_threshold)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get paginated inventory
    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    inventory_items = result.scalars().all()
    
    # Add available_quantity property to each item
    inventory_responses = []
    for item in inventory_items:
        item_dict = item.__dict__.copy()
        item_dict['available_quantity'] = item.available_quantity
        inventory_responses.append(InventoryResponse(**item_dict))
    
    return PaginatedResponse(
        data=inventory_responses,
        total=total or 0,
        page=page,
        size=size,
        pages=(total + size - 1) // size if total else 0
    )


@router.get(
    "/product/{product_id}",
    response_model=InventoryResponse,
    summary="Get inventory by product",
    description="Get inventory information for a specific product",
    responses={
        200: {"description": "Inventory retrieved successfully"},
        404: {"description": "Inventory not found"}
    }
)
async def get_inventory_by_product(
    product_id: str,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Get inventory by product ID (admin only)."""
    result = await db.execute(
        select(Inventory).where(Inventory.product_id == product_id)
    )
    inventory = result.scalar_one_or_none()
    
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found for this product"
        )
    
    inventory_dict = inventory.__dict__.copy()
    inventory_dict['available_quantity'] = inventory.available_quantity
    
    return InventoryResponse(**inventory_dict)


@router.get(
    "/{inventory_id}",
    response_model=InventoryResponse,
    summary="Get inventory",
    description="Get inventory by ID (admin only)",
    responses={
        200: {"description": "Inventory retrieved successfully"},
        404: {"description": "Inventory not found"}
    }
)
async def get_inventory(
    inventory_id: str,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Get inventory by ID (admin only)."""
    result = await db.execute(
        select(Inventory).where(Inventory.id == inventory_id)
    )
    inventory = result.scalar_one_or_none()
    
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found"
        )
    
    inventory_dict = inventory.__dict__.copy()
    inventory_dict['available_quantity'] = inventory.available_quantity
    
    return InventoryResponse(**inventory_dict)


@router.post(
    "",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create inventory",
    description="Create inventory entry for a product (admin only)",
    responses={
        201: {"description": "Inventory created successfully"},
        404: {"description": "Product not found"},
        409: {"description": "Inventory already exists for this product"}
    }
)
async def create_inventory(
    inventory_data: InventoryCreate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Create inventory entry (admin only)."""
    # Check if product exists
    product_result = await db.execute(
        select(Product).where(Product.id == inventory_data.product_id)
    )
    product = product_result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check if inventory already exists
    existing_result = await db.execute(
        select(Inventory).where(Inventory.product_id == inventory_data.product_id)
    )
    existing = existing_result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Inventory already exists for this product"
        )
    
    # Create inventory
    inventory = Inventory(
        product_id=inventory_data.product_id,
        quantity=inventory_data.quantity,
        low_stock_threshold=inventory_data.low_stock_threshold
    )
    
    db.add(inventory)
    await db.commit()
    await db.refresh(inventory)
    
    inventory_dict = inventory.__dict__.copy()
    inventory_dict['available_quantity'] = inventory.available_quantity
    
    return InventoryResponse(**inventory_dict)


@router.patch(
    "/{inventory_id}",
    response_model=InventoryResponse,
    summary="Update inventory",
    description="Update inventory information (admin only)",
    responses={
        200: {"description": "Inventory updated successfully"},
        404: {"description": "Inventory not found"}
    }
)
async def update_inventory(
    inventory_id: str,
    inventory_update: InventoryUpdate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update inventory information (admin only)."""
    result = await db.execute(
        select(Inventory).where(Inventory.id == inventory_id)
    )
    inventory = result.scalar_one_or_none()
    
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found"
        )
    
    # Update fields
    update_data = inventory_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(inventory, field, value)
    
    await db.commit()
    await db.refresh(inventory)
    
    inventory_dict = inventory.__dict__.copy()
    inventory_dict['available_quantity'] = inventory.available_quantity
    
    return InventoryResponse(**inventory_dict)


@router.post(
    "/{inventory_id}/adjust",
    response_model=InventoryResponse,
    summary="Adjust inventory",
    description="Adjust inventory quantity (admin only)",
    responses={
        200: {"description": "Inventory adjusted successfully"},
        404: {"description": "Inventory not found"},
        400: {"description": "Invalid adjustment"}
    }
)
async def adjust_inventory(
    inventory_id: str,
    adjustment: InventoryAdjust,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Adjust inventory quantity (admin only)."""
    result = await db.execute(
        select(Inventory).where(Inventory.id == inventory_id)
    )
    inventory = result.scalar_one_or_none()
    
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found"
        )
    
    # Calculate new quantity
    new_quantity = inventory.quantity + adjustment.quantity_change
    
    if new_quantity < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adjustment would result in negative inventory"
        )
    
    # Update quantity
    inventory.quantity = new_quantity
    
    await db.commit()
    await db.refresh(inventory)
    
    inventory_dict = inventory.__dict__.copy()
    inventory_dict['available_quantity'] = inventory.available_quantity
    
    return InventoryResponse(**inventory_dict)


@router.get(
    "/low-stock/alert",
    response_model=List[InventoryResponse],
    summary="Get low stock alerts",
    description="Get list of products with low stock (admin only)",
    responses={
        200: {"description": "Low stock items retrieved successfully"}
    }
)
async def get_low_stock_alerts(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Get low stock alerts (admin only)."""
    result = await db.execute(
        select(Inventory)
        .where(Inventory.quantity <= Inventory.low_stock_threshold)
        .order_by(Inventory.quantity.asc())
    )
    inventory_items = result.scalars().all()
    
    inventory_responses = []
    for item in inventory_items:
        item_dict = item.__dict__.copy()
        item_dict['available_quantity'] = item.available_quantity
        inventory_responses.append(InventoryResponse(**item_dict))
    
    return inventory_responses
