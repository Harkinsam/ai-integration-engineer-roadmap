"""Order API router - endpoints for order operations."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db
from mentorship_lab.schemas.payment import (
    FulfillmentRead,
    OrderListResponse,
    OrderRead,
)
from mentorship_lab.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


async def get_order_service(
    session: AsyncSession = Depends(get_db),
) -> OrderService:
    """Dependency provider for OrderService."""
    return OrderService(session)


@router.get(
    "",
    response_model=OrderListResponse,
    summary="Get user orders (paginated)",
)
async def get_user_orders(
    service: Annotated[OrderService, Depends(get_order_service)],
    user_id: str = Query("anonymous", description="User ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> OrderListResponse:
    """Get paginated list of orders for a user.

    Args:
        user_id: User ID (default: anonymous)
        page: Page number (1-indexed)
        page_size: Items per page (max 100)

    Returns:
        OrderListResponse with orders and pagination info
    """
    orders, total = await service.get_user_orders(user_id, page, page_size)
    return OrderListResponse.create(orders, total, page, page_size)


@router.get(
    "/fulfillments",
    response_model=list[FulfillmentRead],
    summary="List all fulfillments",
)
async def list_fulfillments(
    service: Annotated[OrderService, Depends(get_order_service)],
    status: str | None = Query(None, description="Filter by fulfillment status"),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
) -> list[FulfillmentRead]:
    """List all fulfillments with optional status filter.

    Args:
        status: Filter by fulfillment status (pending, processing, shipped, delivered, failed)
        limit: Maximum results to return

    Returns:
        List of FulfillmentRead
    """
    from mentorship_lab.models.payment import Fulfillment, FulfillmentStatus
    from sqlalchemy import select

    stmt = select(Fulfillment).limit(limit)
    if status:
        try:
            stmt = stmt.where(Fulfillment.status == FulfillmentStatus(status))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid fulfillment status: {status}",
            )

    result = await service.session.execute(stmt)
    fulfillments = list(result.scalars().all())
    return fulfillments


@router.get(
    "/{order_id}/fulfillment",
    response_model=FulfillmentRead,
    summary="Get order fulfillment details",
)
async def get_order_fulfillment(
    order_id: int,
    service: Annotated[OrderService, Depends(get_order_service)],
) -> FulfillmentRead:
    """Get fulfillment details for an order.

    Args:
        order_id: Order ID

    Returns:
        FulfillmentRead with tracking and status details
    """
    order = await service.get_order(order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    if not order.fulfillment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fulfillment for order {order_id} not found",
        )
    return order.fulfillment


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    summary="Get order by ID",
)
async def get_order(
    order_id: int,
    service: Annotated[OrderService, Depends(get_order_service)],
) -> OrderRead:
    """Get order details by ID with items and fulfillment.

    Args:
        order_id: Order ID

    Returns:
        OrderRead with full details
    """
    order = await service.get_order(order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return order


@router.get(
    "/number/{order_number}",
    response_model=OrderRead,
    summary="Get order by order number",
)
async def get_order_by_number(
    order_number: str,
    service: Annotated[OrderService, Depends(get_order_service)],
) -> OrderRead:
    """Get order details by order number.

    Args:
        order_number: Order number (e.g., ORD-20260729-ABC123)

    Returns:
        OrderRead with full details
    """
    order = await service.get_order_by_number(order_number)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_number} not found",
        )
    return order


@router.patch(
    "/{order_id}/status",
    response_model=OrderRead,
    summary="Update order status",
)
async def update_order_status(
    order_id: int,
    status: str,
    service: Annotated[OrderService, Depends(get_order_service)],
) -> OrderRead:
    """Update order status.

    Args:
        order_id: Order ID
        status: New status (pending, confirmed, processing, shipped, delivered, cancelled, refunded)

    Returns:
        Updated OrderRead
    """
    from mentorship_lab.models.payment import OrderStatus

    try:
        order_status = OrderStatus(status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {status}",
        )

    order = await service.update_order_status(order_id, order_status)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return order


@router.patch(
    "/{order_id}/fulfillment",
    response_model=FulfillmentRead,
    summary="Update fulfillment details",
)
async def update_fulfillment(
    order_id: int,
    service: Annotated[OrderService, Depends(get_order_service)],
    tracking_number: str | None = None,
    carrier: str | None = None,
    status: str | None = None,
    notes: str | None = None,
) -> FulfillmentRead:
    """Update fulfillment details for an order.

    Args:
        order_id: Order ID
        tracking_number: Tracking number
        carrier: Carrier name
        status: Fulfillment status (pending, processing, shipped, delivered, cancelled, returned)
        notes: Additional notes

    Returns:
        Updated FulfillmentRead
    """
    from mentorship_lab.models.payment import FulfillmentStatus

    fulfillment_status = None
    if status:
        try:
            fulfillment_status = FulfillmentStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid fulfillment status: {status}",
            )

    fulfillment = await service.update_fulfillment(
        order_id,
        tracking_number=tracking_number,
        carrier=carrier,
        status=fulfillment_status,
        notes=notes,
    )
    if not fulfillment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found or has no fulfillment",
        )
    return fulfillment