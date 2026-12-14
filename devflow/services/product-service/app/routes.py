from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user_id
from .database import get_db
from .models import Product
from .schemas import ProductCreate, ProductList, ProductResponse, ProductUpdate

router = APIRouter()


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
    dependencies=[Depends(get_current_user_id)],
)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    try:
        db.add(product)
        db.commit()
        db.refresh(product)
        return product
    except IntegrityError:
        db.rollback()
        raise HTTPException(  # noqa: B904 - intentional 409 translation
            status_code=status.HTTP_409_CONFLICT,
            detail=f"SKU '{payload.sku}' already exists",
        )


@router.get(
    "/",
    response_model=ProductList,
    summary="List products with optional category filter",
    dependencies=[Depends(get_current_user_id)],
)
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = Query(None, description="Filter by category"),
    in_stock: bool | None = Query(None, description="Filter to only in-stock items"),
    db: Session = Depends(get_db),
):
    q = db.query(Product).filter(Product.is_active.is_(True))  # noqa: E712
    if category:
        q = q.filter(Product.category == category)
    if in_stock is True:
        q = q.filter(Product.stock > 0)
    total = q.count()
    products = q.order_by(Product.created_at.desc()).offset(skip).limit(limit).all()
    return ProductList(products=products, total=total, skip=skip, limit=limit)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get a product by ID",
    dependencies=[Depends(get_current_user_id)],
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update a product",
    dependencies=[Depends(get_current_user_id)],
)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.patch(
    "/{product_id}/stock",
    response_model=ProductResponse,
    summary="Adjust stock level",
    dependencies=[Depends(get_current_user_id)],
)
def adjust_stock(
    product_id: int,
    delta: int = Query(..., description="Positive to add, negative to remove"),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    # Atomic guard: a single UPDATE ... WHERE stock + delta >= 0. The old
    # read-modify-write lost concurrent updates and could oversell stock.
    result = db.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock + delta >= 0)
        .values(stock=Product.stock + delta)
    )
    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Current: {product.stock}, requested delta: {delta}",
        )
    db.commit()
    db.refresh(product)
    return product


@router.delete(
    "/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Soft-delete a product"
)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    product.is_active = False
    db.commit()
