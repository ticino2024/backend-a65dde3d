"""Product endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.db.session import get_db
from app.db.models.user import User, UserRole
from app.db.models.product import Product
from app.db.models.inventory import Inventory
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse, ProductWithInventory
from app.schemas.common import PaginatedResponse
from app.api.deps import get_current_user, require_role, get_optional_user

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[ProductWithInventory],
    summary="List products",
    description="Get list of products with optional filtering",
    responses={
        200: {"description": "Products retrieved successfully"}
    }
)
async def list_products(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search in name or description"),
    in_stock: Optional[bool] = Query(None, description="Filter by stock availability"),
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """List products with pagination and filtering."""
    query = select(Product).where(Product.is_active == True)
    
    # Apply filters
    if category:
        query = query.where(Product.category == category)
    
    if search:
        query = query.where(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%")
            )
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get paginated products
    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    products = result.scalars().all()
    
    # Fetch inventory information
    products_with_inventory = []
    for product in products:
        inventory_result = await db.execute(
            select(Inventory).where(Inventory.product_id == product.id)
        )
        inventory = inventory_result.scalar_one_or_none()
        
        if inventory:
            product_dict = {
                **product.__dict__,
                "stock_quantity": inventory.available_quantity,
                "low_stock_threshold": inventory.low_stock_threshold,
                "is_in_stock": inventory.available_quantity > 0
            }
        else:
            product_dict = {
                **product.__dict__,
                "stock_quantity": 0,
                "low_stock_threshold": 10,
                "is_in_stock": False
            }
        
        # Filter by stock if requested
        if in_stock is not None:
            if in_stock and not product_dict["is_in_stock"]:
                continue
            if not in_stock and product_dict["is_in_stock"]:
                continue
        
        products_with_inventory.append(ProductWithInventory(**product_dict))
    
    return PaginatedResponse(
        data=products_with_inventory,
        total=total or 0,
        page=page,
        size=size,
        pages=(total + size - 1) // size if total else 0
    )


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create product",
    description="Create a new product (admin only)",
    responses={
        201: {"description": "Product created successfully"},
        409: {"description": "Product with this SKU already exists"}
    }
)
async def create_product(
    product_data: ProductCreate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Create a new product (admin only)."""
    # Check if SKU already exists
    result = await db.execute(select(Product).where(Product.sku == product_data.sku))
    existing_product = result.scalar_one_or_none()
    
    if existing_product:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product with this SKU already exists"
        )
    
    # Create product
    product = Product(
        name=product_data.name,
        description=product_data.description,
        price=product_data.price,
        sku=product_data.sku,
        category=product_data.category,
        image_url=product_data.image_url
    )
    
    db.add(product)
    await db.flush()
    
    # Create inventory entry
    inventory = Inventory(
        product_id=product.id,
        quantity=product_data.initial_stock
    )
    
    db.add(inventory)
    await db.commit()
    await db.refresh(product)
    
    return product


@router.get(
    "/{product_id}",
    response_model=ProductWithInventory,
    summary="Get product",
    description="Get product by ID with inventory information",
    responses={
        200: {"description": "Product retrieved successfully"},
        404: {"description": "Product not found"}
    }
)
async def get_product(
    product_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get product by ID."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product or not product.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Get inventory
    inventory_result = await db.execute(
        select(Inventory).where(Inventory.product_id == product.id)
    )
    inventory = inventory_result.scalar_one_or_none()
    
    product_dict = {
        **product.__dict__,
        "stock_quantity": inventory.available_quantity if inventory else 0,
        "low_stock_threshold": inventory.low_stock_threshold if inventory else 10,
        "is_in_stock": (inventory.available_quantity > 0) if inventory else False
    }
    
    return ProductWithInventory(**product_dict)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update product",
    description="Update product information (admin only)",
    responses={
        200: {"description": "Product updated successfully"},
        404: {"description": "Product not found"}
    }
)
async def update_product(
    product_id: str,
    product_update: ProductUpdate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update product information (admin only)."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Update fields
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    
    await db.commit()
    await db.refresh(product)
    
    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete product",
    description="Soft delete product (admin only)",
    responses={
        204: {"description": "Product deleted successfully"},
        404: {"description": "Product not found"}
    }
)
async def delete_product(
    product_id: str,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Soft delete product (admin only)."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    product.is_active = False
    await db.commit()


@router.get(
    "/categories/list",
    response_model=List[str],
    summary="List categories",
    description="Get list of all product categories",
    responses={
        200: {"description": "Categories retrieved successfully"}
    }
)
async def list_categories(db: AsyncSession = Depends(get_db)):
    """List all product categories."""
    result = await db.execute(
        select(Product.category)
        .where(Product.is_active == True, Product.category.isnot(None))
        .distinct()
    )
    categories = result.scalars().all()
    return categories
