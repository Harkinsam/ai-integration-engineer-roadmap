"""
Agent Tool Schemas

Pydantic models for tool inputs/outputs that wrap existing FastAPI endpoints.
These define the contract between the LLM and your backend APIs.
"""

from typing import Annotated, Any, List, Optional, TypedDict
from pydantic import BaseModel, Field, ConfigDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


# =============================================================================
# Product Search (wraps POST /search/semantic)
# =============================================================================

class SearchProductsInput(BaseModel):
    """Input for semantic product search."""
    query: str = Field(..., min_length=1, max_length=500, description="Natural language search query")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results")
    category: Optional[str] = Field(default=None, description="Filter by category")
    min_price: Optional[int] = Field(default=None, ge=0, description="Minimum price in cents")
    max_price: Optional[int] = Field(default=None, ge=0, description="Maximum price in cents")
    in_stock_only: bool = Field(default=False, description="Only in-stock products")


class ProductHit(BaseModel):
    """Single product result from search."""
    product_id: int
    title: str
    category: str
    price: int
    rating: float
    in_stock: bool
    score: float

    model_config = ConfigDict(from_attributes=True)


class SearchProductsOutput(BaseModel):
    """Output from semantic product search."""
    query: str
    results: List[ProductHit]
    total_found: int


# =============================================================================
# Product Detail (wraps GET /products/{id})
# =============================================================================

class GetProductInput(BaseModel):
    product_id: int = Field(..., description="Product ID to fetch")


class ProductDetail(BaseModel):
    """Full product details from catalog."""
    id: int
    title: str
    category: str
    price: int
    quantity: int
    rating: float
    in_stock: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# Cart Operations (wrap POST /cart/items, GET /cart)
# =============================================================================

class AddToCartInput(BaseModel):
    product_id: int = Field(..., description="Product to add")
    quantity: int = Field(default=1, ge=1, le=100, description="Quantity to add")
    user_id: Optional[str] = Field(default=None, description="Customer's name or user ID")


class GetCartInput(BaseModel):
    """Input for viewing cart."""
    user_id: Optional[str] = Field(default=None, description="Customer's name or user ID")


class CartItem(BaseModel):
    product_id: int
    title: Optional[str] = None
    product_title: Optional[str] = None
    price: Optional[int] = None
    unit_price: Optional[int] = None
    quantity: int = 1
    subtotal: Optional[int] = None
    total_price: Optional[int] = None
    id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, extra="ignore")

    def model_post_init(self, __context: Any) -> None:
        if not self.title and self.product_title:
            self.title = self.product_title
        elif not self.product_title and self.title:
            self.product_title = self.title

        if self.price is None and self.unit_price is not None:
            self.price = self.unit_price
        elif self.unit_price is None and self.price is not None:
            self.unit_price = self.price

        if self.subtotal is None and self.total_price is not None:
            self.subtotal = self.total_price
        elif self.total_price is None and self.subtotal is not None:
            self.total_price = self.subtotal
        elif self.subtotal is None and self.price is not None:
            self.subtotal = self.price * self.quantity
            self.total_price = self.subtotal


class CartRead(BaseModel):
    id: Optional[int] = None
    user_id: Optional[str] = None
    is_active: Optional[bool] = True
    items: List[CartItem] = []
    total: Optional[int] = None
    total_items: Optional[int] = None
    total_price: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, extra="ignore")

    def model_post_init(self, __context: Any) -> None:
        if self.total_items is None:
            self.total_items = sum(item.quantity for item in self.items)
        if self.total_price is None:
            self.total_price = self.total if self.total is not None else sum(item.subtotal or 0 for item in self.items)
        if self.total is None:
            self.total = self.total_price


# =============================================================================
# Checkout & Orders (wrap POST /cart/checkout/initiate, GET /orders/{id})
# =============================================================================

class InitiateCheckoutInput(BaseModel):
    """Input for initiating checkout with payment."""
    customer_email: str = Field(..., description="Customer email")
    customer_name: Optional[str] = Field(default="customer", description="Customer name")
    customer_phone: Optional[str] = Field(default="+2348000000000", description="Customer phone")
    user_id: Optional[str] = Field(default=None, description="Customer name or user ID")


class PaymentInitResponse(BaseModel):
    """Response from checkout initiation (Flutterwave)."""
    payment_url: str = Field(..., description="URL to redirect user for payment")
    tx_ref: str = Field(..., description="Transaction reference")
    payment_id: int = Field(..., description="Payment transaction ID")


class OrderRead(BaseModel):
    id: int
    status: str
    total_amount: int
    order_number: Optional[str] = None
    currency: Optional[str] = "NGN"
    items: List[CartItem] = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, extra="ignore")


class CheckoutOutput(BaseModel):
    """Output from checkout initiation."""
    payment_url: str
    tx_ref: str
    payment_id: int


# =============================================================================
# Payment Verification (wrap GET /payments/verify/{tx_ref})
# =============================================================================

class VerifyPaymentInput(BaseModel):
    tx_ref: Optional[str] = Field(default=None, description="Transaction reference from checkout initiation")


class VerifyPaymentOutput(BaseModel):
    status: str = Field(..., description="Payment status: successful, failed, pending")
    amount: int = Field(..., description="Amount in kobo/cents")
    currency: str
    tx_ref: str
    gateway_ref: Optional[str] = None
    customer_email: Optional[str] = None
    paid_at: Optional[str] = None
    order_id: Optional[int] = Field(default=None, description="Created Order ID")
    order_number: Optional[str] = Field(default=None, description="Created Order Number")

    model_config = ConfigDict(from_attributes=True, extra="ignore")


# =============================================================================
# Order Status (wrap GET /orders/{id})
# =============================================================================

class GetOrderStatusInput(BaseModel):
    order_id: int = Field(..., description="Order to check")


class GetOrderStatusOutput(BaseModel):
    order: OrderRead


# =============================================================================
# Unified Tool Result (for consistent error handling)
# =============================================================================

class ToolResult(BaseModel):
    """Standardized tool response - success or error."""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None
    error_code: Optional[str] = None

    @classmethod
    def ok(cls, data: dict) -> "ToolResult":
        return cls(success=True, data=data)

    @classmethod
    def fail(cls, error: str, error_code: str = "TOOL_ERROR") -> "ToolResult":
        return cls(success=False, error=error, error_code=error_code)


# =============================================================================
# Tool Name Constants (for logging/debugging)
# =============================================================================

class ToolNames:
    SEARCH_PRODUCTS = "search_products"
    GET_PRODUCT = "get_product"
    ADD_TO_CART = "add_to_cart"
    GET_CART = "get_cart"
    CHECKOUT = "checkout"
    PAY_ORDER = "pay_order"
    GET_ORDER_STATUS = "get_order_status"

    ALL = [
        SEARCH_PRODUCTS,
        GET_PRODUCT,
        ADD_TO_CART,
        GET_CART,
        CHECKOUT,
        PAY_ORDER,
        GET_ORDER_STATUS,
    ]


# =============================================================================
# Agent Session State
# =============================================================================

class AgentState(BaseModel):
    """Conversation state maintained across turns."""

    model_config = ConfigDict(extra="allow")

    messages: list[Any] = Field(default_factory=list, description="Conversation messages")
    cart_id: Optional[str] = Field(default=None, description="Active cart ID")
    order_id: Optional[int] = Field(default=None, description="Active order ID")
    tx_ref: Optional[str] = Field(default=None, description="Stored transaction reference for payment verification")
    payment_url: Optional[str] = Field(default=None, description="Active checkout payment URL")
    step_count: int = Field(default=0, description="Step counter")
    max_steps: int = Field(default=100, description="Maximum steps allowed per session")
    last_tool: Optional[str] = Field(default=None, description="Last tool executed")