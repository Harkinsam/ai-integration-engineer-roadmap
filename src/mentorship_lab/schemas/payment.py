"""Payment and Order Pydantic schemas for API validation and serialization."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PaymentInitRequest(BaseModel):
    """Request schema for initiating a payment."""

    cart_id: int | str | None = Field(default=None, description="Cart ID to pay for")
    customer_email: EmailStr = Field(..., description="Customer email for payment")
    customer_name: str | None = Field(None, description="Customer name")
    customer_phone: str | None = Field(None, description="Customer phone number")
    metadata: dict | None = Field(None, description="Additional metadata for the payment")


class PaymentInitResponse(BaseModel):
    """Response schema for payment initialization."""

    payment_url: str = Field(..., description="Flutterwave payment page URL")
    tx_ref: str = Field(..., description="Transaction reference for tracking")
    payment_id: int = Field(..., description="Internal payment transaction ID")


class PaymentVerifyResponse(BaseModel):
    """Response schema for payment verification."""

    status: str = Field(..., description="Payment status")
    amount: int = Field(..., description="Amount in kobo")
    currency: str = Field(..., description="Currency code")
    tx_ref: str = Field(..., description="Transaction reference")
    gateway_ref: str = Field(..., description="Gateway transaction ID")
    paid_at: datetime | None = Field(None, description="Payment completion time")
    gateway_response: dict | None = Field(None, description="Raw gateway response")
    order_id: int | None = Field(None, description="Associated Order ID")
    order_number: str | None = Field(None, description="Associated Order Number")


class FlutterwaveWebhookPayload(BaseModel):
    """Flutterwave webhook payload schema."""

    event: str = Field(..., description="Webhook event type")
    data: dict = Field(..., description="Event data payload")


class PaymentTransactionRead(BaseModel):
    """Schema for reading payment transaction."""

    id: int
    user_id: str | None = None
    cart_id: int | None = None
    order_id: int | None = None

    amount: int
    currency: str
    status: str
    gateway: str

    gateway_tx_ref: str | None = None
    gateway_transaction_id: str | None = None

    payment_link: str | None = None
    customer_email: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None

    meta_info: dict | None = None
    error_message: str | None = None

    created_at: datetime
    updated_at: datetime
    paid_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class OrderItemRead(BaseModel):
    """Schema for reading an order item."""

    id: int
    product_id: int
    product_title: str | None = None
    product_category: str | None = None
    quantity: int
    unit_price: int
    total_price: int

    model_config = ConfigDict(from_attributes=True)


class FulfillmentRead(BaseModel):
    """Schema for reading fulfillment details."""

    id: int
    status: str
    tracking_number: str | None = None
    carrier: str | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    notes: str | None = None

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    """Schema for reading an order."""

    id: int
    order_number: str
    user_id: str | None = None
    cart_id: int | None = None

    status: str
    total_amount: int
    currency: str

    shipping_address: str | None = None
    billing_address: str | None = None

    notes: str | None = None

    items: list[OrderItemRead] = []
    fulfillment: FulfillmentRead | None = None
    payment_transaction: PaymentTransactionRead | None = None

    created_at: datetime
    updated_at: datetime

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