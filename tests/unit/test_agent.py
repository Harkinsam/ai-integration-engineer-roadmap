"""
Agent Unit Tests

Tests for agent tools, schemas, and graph with mocked LLM (no API calls, deterministic).
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from mentorship_lab.agent.schemas import (
    SearchProductsInput,
    SearchProductsOutput,
    ProductHit,
    ToolResult,
    AgentState,
    ToolNames,
    AddToCartInput,
    CartRead,
    CartItem,
    CheckoutOutput,
    OrderRead,
    InitiateCheckoutInput,
    VerifyPaymentInput,
    VerifyPaymentOutput,
    GetOrderStatusInput,
)
from mentorship_lab.agent.tools import (
    call_tool,
    get_tool_definitions,
    TOOL_FUNCTIONS,
    TOOL_INPUT_SCHEMAS,
)
from mentorship_lab.agent.graph import (
    get_agent_graph,
    should_continue,
    SYSTEM_PROMPT,
)


# =============================================================================
# Test Fixtures (Module Level - available to all test classes)
# =============================================================================

@pytest.fixture
def mock_search_results():
    """Mock product search results."""
    return SearchProductsOutput(
        query="running shoes",
        results=[
            ProductHit(
                product_id=1,
                title="Nike Air Zoom",
                category="Footwear",
                price=9999,
                rating=4.5,
                in_stock=True,
                score=0.92,
            ),
            ProductHit(
                product_id=2,
                title="Adidas Ultraboost",
                category="Footwear",
                price=12999,
                rating=4.7,
                in_stock=True,
                score=0.88,
            ),
        ],
        total_found=2,
    )


@pytest.fixture
def mock_cart():
    """Mock cart response."""
    return CartRead(
        items=[
            CartItem(product_id=1, title="Nike Air Zoom", price=9999, quantity=1, subtotal=9999)
        ],
        total_items=1,
        total_price=9999,
    )


@pytest.fixture
def mock_order():
    """Mock order response."""
    return OrderRead(
        id=42,
        status="pending",
        total_amount=9999,
        items=[
            CartItem(product_id=1, title="Nike Air Zoom", price=9999, quantity=1, subtotal=9999)
        ],
    )


@pytest.fixture
def mock_checkout_output():
    """Mock checkout initiation output (Flutterwave)."""
    return CheckoutOutput(
        payment_url="https://flutterwave.com/pay/abc123",
        tx_ref="TXN-20240101-abc123",
        payment_id=1,
    )


@pytest.fixture
def mock_verify_payment_output():
    """Mock payment verification output."""
    return VerifyPaymentOutput(
        status="successful",
        amount=999900,  # in kobo
        currency="NGN",
        tx_ref="TXN-20240101-abc123",
        gateway_ref="FLW-12345",
        customer_email="test@example.com",
        paid_at="2024-01-01T12:00:00Z",
    )


@pytest.fixture
def mock_backend_client(mock_search_results, mock_cart, mock_order, mock_checkout_output, mock_verify_payment_output):
    """Create a mocked backend client."""
    with patch("mentorship_lab.agent.tools.get_backend_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_get_client.return_value = mock_client

        # Configure mock responses
        mock_client.search_products.return_value = mock_search_results.model_dump()
        mock_client.add_to_cart.return_value = mock_cart.model_dump()
        mock_client.get_cart.return_value = mock_cart.model_dump()
        mock_client.initiate_checkout.return_value = mock_checkout_output.model_dump()
        mock_client.verify_payment.return_value = mock_verify_payment_output.model_dump()
        mock_client.get_order.return_value = mock_order.model_dump()
        mock_client.get_product.return_value = {
            "id": 1,
            "title": "Nike Air Zoom",
            "category": "Footwear",
            "price": 9999,
            "quantity": 10,
            "rating": 4.5,
            "in_stock": True,
        }

        yield mock_client


@pytest.fixture
def mock_llm_with_tool_calls():
    """Mock LLM that returns tool calls then final response."""
    from langchain_core.messages import AIMessage

    mock_llm = AsyncMock()
    call_count = 0

    async def mock_ainvoke(messages, **kwargs):
        nonlocal call_count
        call_count += 1

        if call_count == 1:
            # First call: search products
            return AIMessage(
                content="",
                tool_calls=[{
                    "name": "search_products",
                    "args": {"query": "running shoes", "top_k": 5},
                    "id": "call_1"
                }]
            )
        elif call_count == 2:
            # Second call: final response after tool result
            return AIMessage(content="I found running shoes for you!")
        else:
            return AIMessage(content="Done.")

    mock_llm.ainvoke = mock_ainvoke
    mock_llm.bind_tools = lambda tools: mock_llm  # Return self for chaining

    return mock_llm


# =============================================================================
# Schema Tests
# =============================================================================

class TestSchemas:
    """Tests for Pydantic schemas."""

    def test_search_products_input_validation(self):
        """Test search input validation."""
        # Valid input
        inp = SearchProductsInput(query="shoes", top_k=5)
        assert inp.query == "shoes"
        assert inp.top_k == 5
        assert inp.category is None

        # With filters
        inp = SearchProductsInput(query="shoes", category="Footwear", max_price=15000)
        assert inp.category == "Footwear"
        assert inp.max_price == 15000

    def test_search_products_input_invalid_top_k(self):
        """Test top_k bounds."""
        with pytest.raises(ValueError):
            SearchProductsInput(query="test", top_k=0)
        with pytest.raises(ValueError):
            SearchProductsInput(query="test", top_k=21)

    def test_search_products_input_price_bounds(self):
        """Test price validation."""
        with pytest.raises(ValueError):
            SearchProductsInput(query="test", min_price=-1)
        with pytest.raises(ValueError):
            SearchProductsInput(query="test", max_price=-1)

    def test_initiate_checkout_input_validation(self):
        """Test checkout input validation."""
        inp = InitiateCheckoutInput(
            customer_email="test@example.com",
            customer_name="Test User",
            customer_phone="+2348012345678"
        )
        assert inp.customer_email == "test@example.com"
        assert inp.customer_name == "Test User"
        assert inp.customer_phone == "+2348012345678"

    def test_verify_payment_input_validation(self):
        """Test verify payment input validation."""
        inp = VerifyPaymentInput(tx_ref="TXN-123")
        assert inp.tx_ref == "TXN-123"

    def test_tool_result_ok(self):
        """Test ToolResult.ok factory."""
        result = ToolResult.ok({"key": "value"})
        assert result.success is True
        assert result.data == {"key": "value"}
        assert result.error is None

    def test_tool_result_fail(self):
        """Test ToolResult.fail factory."""
        result = ToolResult.fail("Something went wrong", "ERROR_CODE")
        assert result.success is False
        assert result.error == "Something went wrong"
        assert result.error_code == "ERROR_CODE"
        assert result.data is None

    def test_agent_state_defaults(self):
        """Test AgentState default values."""
        state = AgentState()
        assert state.messages == []
        assert state.cart_id is None
        assert state.order_id is None
        assert state.step_count == 0
        assert state.max_steps == 10
        assert state.last_tool is None

    def test_agent_state_extra_fields_allowed(self):
        """Test extra fields allowed for LangGraph internals."""
        state = AgentState(custom_field="test")
        assert state.custom_field == "test"


# =============================================================================
# Tool Definition Tests
# =============================================================================

class TestToolDefinitions:
    """Tests for tool definitions and registry."""

    def test_get_tool_definitions_structure(self):
        """Test tool definitions have correct structure."""
        defs = get_tool_definitions()
        assert len(defs) == 7

        for d in defs:
            assert "name" in d
            assert "description" in d
            assert "parameters" in d
            assert d["name"] in ToolNames.ALL

    def test_tool_functions_registry_complete(self):
        """Test all tools registered."""
        assert set(TOOL_FUNCTIONS.keys()) == set(ToolNames.ALL)
        assert set(TOOL_INPUT_SCHEMAS.keys()) == set(ToolNames.ALL)

    def test_tool_input_schemas_match(self):
        """Test input schemas match expected models."""
        assert TOOL_INPUT_SCHEMAS[ToolNames.SEARCH_PRODUCTS] == SearchProductsInput
        assert TOOL_INPUT_SCHEMAS[ToolNames.ADD_TO_CART] == AddToCartInput
        assert TOOL_INPUT_SCHEMAS[ToolNames.GET_CART] is type(None)  # No input
        assert TOOL_INPUT_SCHEMAS[ToolNames.CHECKOUT] == InitiateCheckoutInput
        assert TOOL_INPUT_SCHEMAS[ToolNames.PAY_ORDER] == VerifyPaymentInput


# =============================================================================
# Tool Execution Tests (with mocked backend client)
# =============================================================================

class TestToolExecution:
    """Tests for tool execution with mocked backend."""

    @pytest.mark.asyncio
    async def test_search_products_tool(self, mock_backend_client, mock_search_results):
        """Test search_products tool execution."""
        from mentorship_lab.agent.tools import search_products

        input_data = SearchProductsInput(query="running shoes", top_k=5)
        result = await search_products(input_data)

        assert result.success is True
        assert result.data is not None
        assert result.data["query"] == "running shoes"
        assert len(result.data["results"]) == 2
        assert result.data["results"][0]["product_id"] == 1

        mock_backend_client.search_products.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_to_cart_tool(self, mock_backend_client, mock_cart):
        """Test add_to_cart tool execution."""
        from mentorship_lab.agent.tools import add_to_cart

        input_data = AddToCartInput(product_id=1, quantity=2)
        result = await add_to_cart(input_data)

        assert result.success is True
        assert result.data["total_items"] == 1
        assert result.data["total_price"] == 9999

        mock_backend_client.add_to_cart.assert_called_once_with(1, 2)

    @pytest.mark.asyncio
    async def test_get_cart_tool(self, mock_backend_client, mock_cart):
        """Test get_cart tool execution."""
        from mentorship_lab.agent.tools import get_cart

        result = await get_cart()

        assert result.success is True
        assert result.data["total_items"] == 1

        mock_backend_client.get_cart.assert_called_once()

    @pytest.mark.asyncio
    async def test_initiate_checkout_tool(self, mock_backend_client, mock_checkout_output):
        """Test initiate_checkout tool execution."""
        from mentorship_lab.agent.tools import initiate_checkout

        input_data = InitiateCheckoutInput(
            customer_email="test@example.com",
            customer_name="Test User",
            customer_phone="+2348012345678"
        )
        result = await initiate_checkout(input_data)

        assert result.success is True
        assert result.data["payment_url"] == "https://flutterwave.com/pay/abc123"
        assert result.data["tx_ref"] == "TXN-20240101-abc123"
        assert result.data["payment_id"] == 1

        mock_backend_client.initiate_checkout.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_payment_tool(self, mock_backend_client, mock_verify_payment_output):
        """Test verify_payment tool execution."""
        from mentorship_lab.agent.tools import verify_payment

        input_data = VerifyPaymentInput(tx_ref="TXN-20240101-abc123")
        result = await verify_payment(input_data)

        assert result.success is True
        assert result.data["status"] == "successful"
        assert result.data["tx_ref"] == "TXN-20240101-abc123"
        assert result.data["gateway_ref"] == "FLW-12345"

        mock_backend_client.verify_payment.assert_called_once_with("TXN-20240101-abc123")

    @pytest.mark.asyncio
    async def test_get_order_status_tool(self, mock_backend_client, mock_order):
        """Test get_order_status tool execution."""
        from mentorship_lab.agent.tools import get_order_status

        input_data = GetOrderStatusInput(order_id=42)
        result = await get_order_status(input_data)

        assert result.success is True
        assert result.data["order"]["id"] == 42

        mock_backend_client.get_order.assert_called_once_with(42)

    @pytest.mark.asyncio
    async def test_call_tool_unknown_tool(self):
        """Test call_tool with unknown tool name."""
        result = await call_tool("nonexistent_tool", {})
        assert result.success is False
        assert result.error_code == "UNKNOWN_TOOL"

    @pytest.mark.asyncio
    async def test_call_tool_invalid_input(self):
        """Test call_tool with invalid input."""
        result = await call_tool("search_products", {"top_k": "invalid"})  # top_k should be int
        assert result.success is False
        assert result.error_code == "INVALID_INPUT"


# =============================================================================
# Graph Routing Logic Tests
# =============================================================================

class TestGraphRouting:
    """Tests for graph conditional edges."""

    def test_should_continue_max_steps(self):
        """Test max steps guardrail."""
        state = AgentState(step_count=10, max_steps=10)
        assert should_continue(state) == "end"

        state = AgentState(step_count=11, max_steps=10)
        assert should_continue(state) == "end"

    def test_should_continue_has_tool_calls(self):
        """Test continues to act when tool calls present."""
        state = AgentState(step_count=1)
        state.messages.append({
            "role": "assistant",
            "content": "",
            "tool_calls": [{"name": "search_products", "args": {}, "id": "1"}]
        })
        assert should_continue(state) == "act"

    def test_should_continue_no_tool_calls(self):
        """Test goes to respond when no tool calls."""
        state = AgentState(step_count=1)
        state.messages.append({
            "role": "assistant",
            "content": "I found some products for you.",
            "tool_calls": []
        })
        assert should_continue(state) == "respond"

    def test_should_continue_empty_messages(self):
        """Test defaults to respond on empty messages."""
        state = AgentState(step_count=1)
        assert should_continue(state) == "respond"


# =============================================================================
# Integration Test: Mocked LLM Full Agent Run
# =============================================================================

class TestAgentIntegration:
    """Integration tests with fully mocked LLM."""

    @pytest.mark.asyncio
    async def test_agent_run_with_mocked_llm(self, mock_search_results):
        """Test full agent run with mocked LLM and tools."""
        from mentorship_lab.agent.graph import run_agent
        from langchain_core.messages import AIMessage

        # Create a mock LLM that tracks calls across get_llm() invocations
        call_sequence = []

        async def mock_ainvoke(messages, **kwargs):
            call_sequence.append("ainvoke")
            call_num = len(call_sequence)

            if call_num == 1:
                # First call (with tools bound): returns tool call
                return AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "search_products",
                        "args": {"query": "running shoes", "top_k": 5},
                        "id": "call_1"
                    }]
                )
            else:
                # Second call (without tools): final response
                return AIMessage(content="I found running shoes for you!")

        mock_llm = AsyncMock()
        mock_llm.ainvoke = mock_ainvoke
        mock_llm.bind_tools = lambda tools: mock_llm

        with patch("mentorship_lab.agent.graph.get_llm", return_value=mock_llm):
            with patch("mentorship_lab.agent.graph.call_tool") as mock_call_tool:
                mock_call_tool.return_value = ToolResult.ok(mock_search_results.model_dump())

                result = await run_agent(
                    message="Find running shoes",
                    session_id="test-session",
                )

                assert "running shoes" in result["response"].lower()
                assert "search_products" in result["tool_calls"]
                # step_count increments per reason_node execution (tool call + final response = 2)
                assert result["step_count"] >= 1

    @pytest.mark.asyncio
    async def test_agent_checkout_flow(self, mock_search_results, mock_cart, mock_checkout_output):
        """Test agent executes checkout flow (search -> add -> checkout)."""
        from mentorship_lab.agent.graph import run_agent
        from langchain_core.messages import AIMessage

        call_sequence = []
        tool_calls_made = []

        async def mock_ainvoke(messages, **kwargs):
            call_sequence.append("ainvoke")
            call_num = len(call_sequence)

            # Check last assistant message for tool calls
            last_assistant = None
            for msg in reversed(messages):
                if isinstance(msg, AIMessage):
                    last_assistant = msg
                    break

            if call_num == 1:
                # First call: search products
                return AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "search_products",
                        "args": {"query": "shoes", "top_k": 5},
                        "id": "call_1"
                    }]
                )
            elif call_num == 2:
                # After search result, add to cart
                return AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "add_to_cart",
                        "args": {"product_id": 1, "quantity": 1},
                        "id": "call_2"
                    }]
                )
            elif call_num == 3:
                # After add to cart, initiate checkout
                return AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "checkout",
                        "args": {
                            "customer_email": "test@example.com",
                            "customer_name": "Test User",
                            "customer_phone": "+2348012345678"
                        },
                        "id": "call_3"
                    }]
                )
            else:
                # Final response
                return AIMessage(content="Checkout initiated! Visit the payment URL to complete your purchase.")

        mock_llm = AsyncMock()
        mock_llm.ainvoke = mock_ainvoke
        mock_llm.bind_tools = lambda tools: mock_llm

        async def mock_call_tool(tool_name, args):
            tool_calls_made.append(tool_name)
            if tool_name == "search_products":
                return ToolResult.ok(mock_search_results.model_dump())
            elif tool_name == "add_to_cart":
                return ToolResult.ok(mock_cart.model_dump())
            elif tool_name == "checkout":
                return ToolResult.ok(mock_checkout_output.model_dump())
            return ToolResult.ok({})

        with patch("mentorship_lab.agent.graph.get_llm", return_value=mock_llm):
            with patch("mentorship_lab.agent.graph.call_tool", side_effect=mock_call_tool):
                result = await run_agent(
                    message="Find shoes, add to cart, and checkout",
                    session_id="test-session-2",
                )

                assert "search_products" in tool_calls_made
                assert "add_to_cart" in tool_calls_made
                assert "checkout" in tool_calls_made


# =============================================================================
# Error Handling Tests
# =============================================================================

class TestErrorHandling:
    """Tests for error paths."""

    @pytest.mark.asyncio
    async def test_tool_error_propagates(self, mock_backend_client):
        """Test tool errors are caught and returned as ToolResult.fail."""
        from mentorship_lab.agent.tools import search_products
        import httpx

        # Make backend client raise error
        mock_backend_client.search_products.side_effect = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=MagicMock(status_code=404)
        )

        input_data = SearchProductsInput(query="test")
        result = await search_products(input_data)

        assert result.success is False
        assert result.error_code == "SEARCH_ERROR"
        assert "failed" in result.error.lower()

    @pytest.mark.asyncio
    async def test_agent_handles_tool_failure(self, mock_llm_with_tool_calls):
        """Test agent continues after tool failure."""
        from mentorship_lab.agent.graph import run_agent

        with patch("mentorship_lab.agent.graph.get_llm", return_value=mock_llm_with_tool_calls):
            with patch("mentorship_lab.agent.graph.call_tool") as mock_call_tool:
                # First tool fails
                mock_call_tool.return_value = ToolResult.fail("Search failed", "SEARCH_ERROR")

                result = await run_agent(
                    message="Find products",
                    session_id="test-error",
                )

                # Should still get a response (LLM handles error)
                assert result["response"] is not None
                assert len(result["response"]) > 0


# =============================================================================
# System Prompt Test
# =============================================================================

class TestSystemPrompt:
    """Test system prompt content."""

    def test_system_prompt_contains_key_rules(self):
        """Test system prompt has critical rules."""
        assert "NEVER ask for or accept raw credit card numbers" in SYSTEM_PROMPT
        assert "Flutterwave" in SYSTEM_PROMPT
        assert "payment_url" in SYSTEM_PROMPT
        assert "tx_ref" in SYSTEM_PROMPT
        assert "search_products" in SYSTEM_PROMPT
        assert "add_to_cart" in SYSTEM_PROMPT
        assert "checkout" in SYSTEM_PROMPT
        assert "pay_order" in SYSTEM_PROMPT
        assert "pm_card_visa" not in SYSTEM_PROMPT  # Stripe-specific, not in Flutterwave flow


# =============================================================================
# Test Configuration
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])