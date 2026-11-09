"""Order and Fulfillment Pydantic schemas for API validation and serialization."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OrderItemRead(BaseModel):
    """Schema for reading an order item."""

    id: int
    product_id: int
    product_title: str | None = None
    quantity: int
    unit_price: int
    total_price: int

    model_config = ConfigDict(from_attributes=True)


class FulfillmentRead(BaseModel):
    """Schema for reading fulfillment details."""

    id: int
    order_id: int
    status: str
    tracking_number: str | None = None
    carrier: str | None = None
    shipped_at: str | None = None
    delivered_at: str | None = None
    notes: str | None = None
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    """Schema for reading an order."""

    id: int
    order_number: str
    user_id: str | None = None
    customer_email: str
    total_amount: int
    currency: str
    status: str
    payment_tx_id: int | None = None
    fulfillment: FulfillmentRead | None = None
    items: list[OrderItemRead] = []
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    """Paginated order list response."""

    items: list[OrderRead]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def create(
        cls, items: list[OrderRead], total: int, page: int, page_size: int
    ) -> "OrderListResponse":
        total_pages = (total + page_size - 1) // page_size
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


class OrderCreateFromPayment(BaseModel):
    """Internal schema for creating order from successful payment."""

    payment_tx_id: int
    order_number: str
    customer_email: str
    total_amount: int
    currency: str = "NGN"
    status: str = "confirmed"
    items: list[dict[str, Any]]


class FulfillmentCreate(BaseModel):
    """Schema for creating fulfillment."""

    order_id: int
    status: str = "pending"
    tracking_number: str | None = None
    carrier: str | None = None
    notes: str | None = None


class FulfillmentUpdate(BaseModel):
    """Schema for updating fulfillment."""

    status: str | None = None
    tracking_number: str | None = None
    carrier: str | None = None
    notes: str | None = None