"""Payment, Order, OrderItem, and Fulfillment SQLAlchemy models."""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from mentorship_lab.database import Base

if TYPE_CHECKING:
    from mentorship_lab.models.cart import Cart
    from mentorship_lab.models.product import Product


class PaymentGateway(str, PyEnum):
    FLUTTERWAVE = "flutterwave"
    STRIPE = "stripe"
    PAYSTACK = "paystack"


class PaymentStatus(str, PyEnum):
    PENDING = "pending"
    INITIATED = "initiated"
    PROCESSING = "processing"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class OrderStatus(str, PyEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class FulfillmentStatus(str, PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    FAILED = "failed"


class PaymentTransaction(Base):
    """Payment transaction record for tracking payment lifecycle."""

    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tx_ref: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    gateway_ref: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    gateway_tx_ref: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    gateway_transaction_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    payment_link: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    gateway: Mapped[PaymentGateway] = mapped_column(
        Enum(PaymentGateway), nullable=False, default=PaymentGateway.FLUTTERWAVE
    )

    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="NGN")

    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING, index=True
    )

    user_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    customer_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    meta_info: Mapped[dict | None] = mapped_column(Text, nullable=True)

    cart_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("carts.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    cart: Mapped["Cart"] = relationship("Cart", back_populates="payments")

    @property
    def metadata_dict(self) -> dict | None:
        """Alias for meta_info field for schema compatibility."""
        return self.meta_info

    def __repr__(self):
        return f"<PaymentTransaction(id={self.id}, tx_ref={self.tx_ref}, status={self.status}, amount={self.amount})>"


class Order(Base):
    """Order model representing a customer order."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    user_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    customer_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    shipping_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    billing_address: Mapped[str | None] = mapped_column(Text, nullable=True)

    subtotal: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)
    total: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False)  # in naira
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="NGN")

    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), nullable=False, default=OrderStatus.CONFIRMED, index=True
    )

    payment_tx_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("payment_transactions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    fulfillment: Mapped["Fulfillment | None"] = relationship(
        "Fulfillment", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )
    payment_transaction: Mapped["PaymentTransaction | None"] = relationship(
        "PaymentTransaction", backref="orders"
    )

    def __repr__(self):
        return f"<Order(id={self.id}, order_number={self.order_number}, status={self.status}, total={self.total_amount})>"


class OrderItem(Base):
    """Order item model representing a line item in an order."""

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )

    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)  # in naira
    total_price: Mapped[int] = mapped_column(Integer, nullable=False)  # in naira

    product_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    product_category: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    order: Mapped["Order"] = relationship("Order", back_populates="items")
    product: Mapped["Product"] = relationship("Product")

    def __repr__(self):
        return f"<OrderItem(id={self.id}, order_id={self.order_id}, product_id={self.product_id}, qty={self.quantity})>"


class Fulfillment(Base):
    """Fulfillment model for order shipping and delivery tracking."""

    __tablename__ = "fulfillments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )

    status: Mapped[FulfillmentStatus] = mapped_column(
        Enum(FulfillmentStatus), nullable=False, default=FulfillmentStatus.PENDING, index=True
    )

    tracking_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    carrier: Mapped[str | None] = mapped_column(String(100), nullable=True)

    shipped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    estimated_delivery: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    order: Mapped["Order"] = relationship("Order", back_populates="fulfillment")

    def __repr__(self):
        return f"<Fulfillment(id={self.id}, order_id={self.order_id}, status={self.status})>"