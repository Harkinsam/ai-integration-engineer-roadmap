"""Cart API router - endpoints for cart operations."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db
from mentorship_lab.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartRead,
    CartSummary,
)
from mentorship_lab.schemas.payment import PaymentInitRequest, PaymentInitResponse
from mentorship_lab.services.cart_service import CartService

router = APIRouter(prefix="/cart", tags=["cart"])


async def get_cart_service(
    session: AsyncSession = Depends(get_db),
) -> CartService:
    """Dependency provider for CartService."""
    return CartService(session)


@router.post(
    "/items",
    response_model=CartRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add item to cart",
)
async def add_item(
    item: CartItemCreate,
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Add an item to the user's cart."""
    try:
        return await service.add_item(user_id, item)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "",
    response_model=CartRead,
    summary="Get active cart",
)
async def get_cart(
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Get the active cart for the user."""
    cart = await service.get_cart(user_id)
    if not cart:
        # Return empty cart structure
        return CartRead(id=0, user_id=user_id, is_active=True, items=[], total=0)
    return cart


@router.get(
    "/summary",
    response_model=CartSummary,
    summary="Get cart summary with totals",
)
async def get_cart_summary(
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartSummary:
    """Get cart summary with total and item count."""
    summary = await service.get_summary(user_id)
    if not summary:
        return CartSummary(cart_id=0, user_id=user_id, total=0, item_count=0, items=[])
    return summary


@router.put(
    "/items/{product_id}",
    response_model=CartRead,
    summary="Update item quantity in cart",
)
async def update_item(
    product_id: int,
    item: CartItemUpdate,
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Update item quantity in cart (set to 0 to remove)."""
    try:
        cart = await service.update_item(user_id, product_id, item)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    return cart


@router.delete(
    "/items/{product_id}",
    response_model=CartRead,
    summary="Remove item from cart",
)
async def remove_item(
    product_id: int,
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Remove an item from the cart."""
    cart = await service.remove_item(user_id, product_id)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    return cart


@router.delete(
    "",
    response_model=CartRead,
    summary="Clear all items from cart",
)
async def clear_cart(
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Clear all items from the cart."""
    cart = await service.clear_cart(user_id)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    return cart


@router.post(
    "/checkout/initiate",
    response_model=PaymentInitResponse,
    summary="Initiate checkout with payment",
)
async def initiate_checkout(
    request: PaymentInitRequest,
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> PaymentInitResponse:
    """Initiate checkout by creating a payment transaction.

    This creates a payment record and returns the Flutterwave payment URL.
    The user should be redirected to this URL to complete payment.

    Args:
        request: Payment initiation request with customer details
        service: Cart service
        user_id: User ID

    Returns:
        PaymentInitResponse with payment_url, tx_ref, and payment_id
    """
    # Verify cart belongs to user (for non-anonymous)
    if user_id != "anonymous":
        # Could add ownership check here
        pass

    try:
        response = await service.initiate_checkout(
            user_id=user_id,
            customer_email=request.customer_email,
            customer_name=request.customer_name,
            customer_phone=request.customer_phone,
        )
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate checkout: {str(e)}",
        )


@router.post(
    "/checkout",
    response_model=CartRead,
    summary="Checkout - deactivate cart (legacy)",
)
async def checkout(
    service: Annotated[CartService, Depends(get_cart_service)],
    user_id: str = "anonymous",
) -> CartRead:
    """Checkout - deactivate the current cart (for order creation).

    Note: Use /checkout/initiate for payment flow instead.
    """
    cart = await service.checkout(user_id)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active cart found")
    return cart