"""
Agent Tools

Tools that wrap backend API calls with proper input/output validation.
Each tool is a simple async function that:
1. Validates input with Pydantic
2. Calls backend API via HTTP client
3. Returns standardized ToolResult (success/error)
"""

import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, ValidationError

from mentorship_lab.agent.client import get_backend_client
from mentorship_lab.agent.schemas import (
    ToolResult,
    SearchProductsInput,
    SearchProductsOutput,
    GetProductInput,
    ProductDetail,
    AddToCartInput,
    CartRead,
    InitiateCheckoutInput,
    CheckoutOutput,
    VerifyPaymentInput,
    VerifyPaymentOutput,
    GetOrderStatusInput,
    GetOrderStatusOutput,
    ToolNames,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Tool Implementations
# =============================================================================

async def search_products(input_data: SearchProductsInput) -> ToolResult:
    """
    Search products using semantic search.

    Wraps: POST /search/semantic
    """
    try:
        client = get_backend_client()
        data = await client.search_products(
            query=input_data.query,
            top_k=input_data.top_k,
            category=input_data.category,
            min_price=input_data.min_price,
            max_price=input_data.max_price,
            in_stock_only=input_data.in_stock_only,
        )
        # Validate output
        output = SearchProductsOutput(**data)
        logger.info("%s: query='%s' -> %d results", ToolNames.SEARCH_PRODUCTS, input_data.query, len(output.results))
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.SEARCH_PRODUCTS, e)
        return ToolResult.fail(f"Search failed: {str(e)}", "SEARCH_ERROR")


async def get_product(input_data: GetProductInput) -> ToolResult:
    """
    Get full product details by ID.

    Wraps: GET /products/{id}
    """
    try:
        client = get_backend_client()
        data = await client.get_product(input_data.product_id)
        output = ProductDetail(**data)
        logger.info("%s: product_id=%d -> %s", ToolNames.GET_PRODUCT, input_data.product_id, output.title)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.GET_PRODUCT, e)
        return ToolResult.fail(f"Get product failed: {str(e)}", "PRODUCT_NOT_FOUND")


_last_user_id: str = "customer"


async def add_to_cart(input_data: AddToCartInput) -> ToolResult:
    """
    Add product to cart.

    Wraps: POST /cart/items
    """
    global _last_user_id
    try:
        client = get_backend_client()
        uid = input_data.user_id or _last_user_id or "customer"
        if uid and uid != "anonymous":
            _last_user_id = uid

        data = await client.add_to_cart(
            input_data.product_id,
            input_data.quantity,
            user_id=uid,
        )
        output = CartRead(**data)
        logger.info("%s: product_id=%d qty=%d user_id=%s -> cart total=%d",
                    ToolNames.ADD_TO_CART, input_data.product_id, input_data.quantity, uid, output.total_price)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.ADD_TO_CART, e)
        return ToolResult.fail(f"Add to cart failed: {str(e)}", "CART_ERROR")


async def get_cart(input_data: Optional[Any] = None) -> ToolResult:
    """
    Get current cart contents.

    Wraps: GET /cart
    """
    global _last_user_id
    try:
        client = get_backend_client()
        uid = getattr(input_data, "user_id", None) if input_data else None
        if not uid or uid == "anonymous":
            uid = _last_user_id if _last_user_id != "anonymous" else None
        data = await client.get_cart(user_id=uid)
        output = CartRead(**data)
        logger.info("%s: %d items, total=%d (user_id=%s)", ToolNames.GET_CART, output.total_items, output.total_price, uid)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.GET_CART, e)
        return ToolResult.fail(f"Get cart failed: {str(e)}", "CART_ERROR")


_last_tx_ref: Optional[str] = None


async def initiate_checkout(input_data: InitiateCheckoutInput) -> ToolResult:
    """
    Initiate checkout by creating a Flutterwave payment transaction.

    Wraps: POST /cart/checkout/initiate

    Returns a payment_url that the user must visit to complete payment.
    After payment, use verify_payment with the tx_ref to check status.
    """
    global _last_user_id, _last_tx_ref
    try:
        client = get_backend_client()
        # Use current user_id to find existing cart, fallback to customer_email
        uid = input_data.user_id or _last_user_id or input_data.customer_email or "customer"

        data = await client.initiate_checkout(
            customer_email=input_data.customer_email,
            customer_name=input_data.customer_name or _last_user_id,
            customer_phone=input_data.customer_phone or "+2348000000000",
            user_id=uid,
        )
        output = CheckoutOutput(**data)
        _last_tx_ref = output.tx_ref
        if input_data.customer_email:
            _last_user_id = input_data.customer_email
        logger.info("%s: payment_id=%d tx_ref=%s url=%s (customer_email=%s)",
                    ToolNames.CHECKOUT, output.payment_id, output.tx_ref, output.payment_url, input_data.customer_email)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.CHECKOUT, e)
        return ToolResult.fail(f"Checkout failed: {str(e)}", "CHECKOUT_ERROR")


async def verify_payment(input_data: Optional[VerifyPaymentInput] = None) -> ToolResult:
    """
    Verify payment status by transaction reference.

    Wraps: GET /payments/verify/{tx_ref}

    Call this after user completes payment on Flutterwave payment_url.
    If successful, an order is created automatically.
    """
    global _last_tx_ref
    try:
        ref = input_data.tx_ref if (input_data and input_data.tx_ref) else _last_tx_ref
        if not ref:
            return ToolResult.fail(
                "No transaction reference available to verify payment. Please provide tx_ref or initiate checkout first.",
                "MISSING_TX_REF",
            )
        client = get_backend_client()
        data = await client.verify_payment(ref)
        output = VerifyPaymentOutput(**data)
        logger.info("%s: tx_ref=%s status=%s", ToolNames.PAY_ORDER, ref, output.status)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.PAY_ORDER, e)
        return ToolResult.fail(f"Payment verification failed: {str(e)}", "PAYMENT_ERROR")


async def get_order_status(input_data: GetOrderStatusInput) -> ToolResult:
    """
    Get order status by ID.

    Wraps: GET /orders/{id}
    """
    try:
        client = get_backend_client()
        data = await client.get_order(input_data.order_id)
        # Backend returns order directly, wrap in GetOrderStatusOutput format
        output = GetOrderStatusOutput(order=data)
        logger.info("%s: order_id=%d status=%s", ToolNames.GET_ORDER_STATUS, input_data.order_id, output.order.status)
        return ToolResult.ok(output.model_dump())
    except Exception as e:
        logger.exception("%s failed: %s", ToolNames.GET_ORDER_STATUS, e)
        return ToolResult.fail(f"Get order failed: {str(e)}", "ORDER_NOT_FOUND")


# =============================================================================
# Tool Registry (for dynamic tool calling)
# =============================================================================



@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: type[BaseModel] | None
    handler: Callable


TOOL_REGISTRY: dict[str, ToolSpec] = {
    ToolNames.SEARCH_PRODUCTS: ToolSpec(
        name=ToolNames.SEARCH_PRODUCTS,
        description=(
            "Search products using natural language. "
            "Returns product IDs, titles, prices, and similarity scores."
        ),
        input_schema=SearchProductsInput,
        handler=search_products,
    ),
    ToolNames.GET_PRODUCT: ToolSpec(
        name=ToolNames.GET_PRODUCT,
        description="Get full product details by product ID.",
        input_schema=GetProductInput,
        handler=get_product,
    ),
    ToolNames.ADD_TO_CART: ToolSpec(
        name=ToolNames.ADD_TO_CART,
        description="Add a product to the customer's cart. Requires product_id, quantity, and user_id (customer's name).",
        input_schema=AddToCartInput,
        handler=add_to_cart,
    ),
    ToolNames.GET_CART: ToolSpec(
        name=ToolNames.GET_CART,
        description="View the current customer's cart contents and total.",
        input_schema=None,
        handler=get_cart,
    ),
    ToolNames.CHECKOUT: ToolSpec(
        name=ToolNames.CHECKOUT,
        description=(
            "Initiate checkout with Flutterwave. "
            "Requires customer email, name, and phone. "
            "Returns a payment URL and transaction reference."
        ),
        input_schema=InitiateCheckoutInput,
        handler=initiate_checkout,
    ),
    ToolNames.PAY_ORDER: ToolSpec(
        name=ToolNames.PAY_ORDER,
        description=(
            "Verify payment status using the transaction reference. "
            "The backend must independently verify payment."
        ),
        input_schema=VerifyPaymentInput,
        handler=verify_payment,
    ),
    ToolNames.GET_ORDER_STATUS: ToolSpec(
        name=ToolNames.GET_ORDER_STATUS,
        description="Check the status of an order by ID.",
        input_schema=GetOrderStatusInput,
        handler=get_order_status,
    ),
}


async def call_tool(
    tool_name: str,
    input_data: dict[str, Any] | None = None,
) -> ToolResult:
    """Validate arguments and execute a registered tool."""

    spec = TOOL_REGISTRY.get(tool_name)

    if spec is None:
        return ToolResult.fail(
            "Unknown tool",
            "UNKNOWN_TOOL",
        )

    raw_input = input_data or {}

    try:
        if spec.input_schema is None:
            if raw_input:
                return ToolResult.fail(
                    "This tool does not accept input",
                    "INVALID_INPUT",
                )
            validated_input = None
        else:
            validated_input = spec.input_schema.model_validate(
                raw_input
            )

    except ValidationError:
        logger.warning("Invalid arguments for tool %s", tool_name)
        return ToolResult.fail(
            "Invalid tool arguments",
            "INVALID_INPUT",
        )

    try:
        return await spec.handler(validated_input)

    except Exception:
        logger.exception("Unexpected error executing tool %s", tool_name)
        return ToolResult.fail(
            "Tool execution failed",
            "TOOL_EXECUTION_ERROR",
        )


def get_tool_definitions() -> list[dict[str, Any]]:
    """Generate tool definitions from the registry."""

    definitions = []

    for spec in TOOL_REGISTRY.values():
        parameters = (
            spec.input_schema.model_json_schema()
            if spec.input_schema is not None
            else {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            }
        )

        definitions.append({
            "name": spec.name,
            "description": spec.description,
            "parameters": parameters,
        })

    return definitions
