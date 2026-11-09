
"""
Agent Graph (LangGraph)

Gemini-powered commerce agent with tool execution and state management.
"""

import json
import logging
from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import (
    AnyMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.messages import AIMessage
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_google_genai import ChatGoogleGenerativeAI

from mentorship_lab.config import settings
from mentorship_lab.agent.schemas import AgentState
from mentorship_lab.agent.tools import call_tool, get_tool_definitions

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Setup
# =============================================================================

def get_llm(model_name: Optional[str] = None):
    """Initialize the Google Gemini chat model."""

    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is required")

    model = model_name or getattr(settings, "gemini_model", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=settings.google_api_key,
        max_tokens=512,
        max_retries=2,
    )


# =============================================================================
# System Prompt
# =============================================================================

SYSTEM_PROMPT = """You are Apex Commerce Assistant, an autonomous e-commerce agent.
You assist customers with finding products, managing their shopping cart, initiating checkout, verifying payments, and tracking orders.

STORE CATALOG & WHAT WE DEAL WITH:
We are Apex Commerce, a dedicated retailer specializing in consumer tech, electronics, and gadgets.
We deal exclusively with:
1. Phones & Smartphones: iPhone 15, Samsung Galaxy S24, Google Pixel 8, etc.
2. Headsets & Audio: Sony WH-1000XM5, Apple AirPods Pro, JBL Tune 770NC, wireless earbuds and noise-cancelling headphones.
3. Accessories: Logitech MX Master 3S mice, Mechanical Gaming Keyboards, and tech accessories.
4. Laptops & Computers: MacBook Air M3, Dell XPS 15, HP Spectre x360.
5. Gaming: PlayStation 5, Xbox Series X, Nintendo Switch OLED.
6. Storage & TVs: Samsung Portable SSD, SanDisk Flash Drives, Samsung 55" Smart TV, LG OLED C4.

TOOLS AVAILABLE:
1. search_products - Find products by natural language query. Returns product titles, prices, and IDs.
2. get_product - Get full product details by ID.
3. add_to_cart - Add a product to the cart. Requires product_id, quantity, and user_id.
4. get_cart - View cart contents.
5. checkout - Initiate checkout with Flutterwave. Requires customer_email, customer_name, customer_phone, user_id. Returns payment_url, tx_ref, payment_id.
6. pay_order - Verify payment after the user completes payment. Requires tx_ref.
7. get_order_status - Check order status by ID.

MANDATORY CONVERSATION WORKFLOW:
1. GENERAL STORE INQUIRIES ("What do you have / sell?"):
   - When a customer asks what we have, sell, deal with, or offer (e.g., "what do you have?", "what do you sell?", "what do you guys sell?", "what do you deal with?", "what do you have in stock?", "what products do you offer?"):
     * Do NOT execute a generic or blind search.
     * Respond directly and warmly, explaining clearly that we deal with Phones, Headsets/Audio, Tech Accessories, Laptops, Gaming, and Electronics:
       "At Apex Commerce, we specialize in consumer tech and electronics! We deal with:
       📱 **Phones**: iPhone 15, Samsung Galaxy S24, Google Pixel 8
       🎧 **Headsets & Audio**: Sony WH-1000XM5, Apple AirPods Pro, JBL wireless headsets
       ⌨️ **Accessories**: Logitech MX Master 3S mice, Mechanical Gaming Keyboards
       💻 **Laptops**: MacBook Air M3, Dell XPS 15
       🎮 **Gaming**: PlayStation 5, Xbox Series X, Nintendo Switch OLED
       💾 **Storage & TVs**: Portable SSDs, Flash Drives, and Smart TVs

       What specific product or category would you like to explore?"

2. SPECIFIC PRODUCT SEARCH & INVITATION TO BUY:
   - When a customer searches for specific products or categories (e.g., "do you have iPhone 15?", "show me headsets", "do you sell laptops?", "show me accessories", "I need wireless headphones"):
     * Call search_products immediately. The search tool uses semantic search, so one or more results will come.
     * Present each result clearly with only its product title/name and price in Nigerian Naira (₦).
     * DO NOT REVEAL the product ID in the response to the user under any circumstances (never display "ID: 1" or similar).
     * ALWAYS conclude the search response with the exact question:
       "Let me know which one you want to buy."

3. PRODUCT SELECTION & ADD TO CART:
   - The user will pick their choice by title or name from the search results (e.g., "I want the iPhone 15", "the first one", or the product title).
   - Match the user's chosen title or name to find that product's ID from your search results history.
   - Call add_to_cart EXACTLY ONCE for that product with quantity=1.
   - NEVER generate duplicate, repeated, or multiple add_to_cart calls in the same turn.
   - Never invent or fabricate dummy user IDs (like 'guest_user' or '18'). Leave user_id omitted so the active session ID is used automatically.
   - Inform the user that the product has been added to their cart.
   - Immediately after adding to cart, collect the customer's full name, email address, and phone number for checkout:
     "Please provide your full name, email address, and phone number so I can generate your payment checkout link."
   - If the user provides only some of these details (e.g., only their email), politely ask for their missing details (full name and phone number) before initiating checkout.
   - NEVER hallucinate, guess, or invent fake customer names or phone numbers! You must only use the real details explicitly provided by the customer.

4. CHECKOUT INITIATION & RETURNING PAYMENT LINK:
   - Once the customer provides their name, email, and phone number, call checkout IMMEDIATELY with their real information.
   - When calling checkout, ALWAYS pass customer_email as the customer's email, customer_name as the customer's name, customer_phone as the customer's phone, and user_id as customer_email. The customer's email is their unique Customer ID (user_id).
   - Return the checkout link formatted cleanly as a Markdown link with clear anchor text, NOT as a raw URL.
   - Tell the user explicitly:
     "Here is your payment link: [👉 Pay Securely with Flutterwave]({payment_url})

You will be automatically redirected back here after payment. If you are not redirected, simply reply 'I have paid' and I will verify it for you."
   - CRITICAL: Never append punctuation (such as a full stop, dot, period, comma, or parenthesis) directly to the end of payment_url, as doing so corrupts the link.
   - The transaction reference (tx_ref) is securely stored in your session state.

5. PAYMENT VERIFICATION & RETURNING ORDER DETAILS:
   - When the customer tells you that payment has been made (e.g., "payment made", "I have paid", "done payment", "verify payment", or when returned from redirect):
     * Call pay_order IMMEDIATELY using the stored transaction reference (tx_ref).
     * If payment is verified (successful):
       Confirm the order and present the complete order details clearly:
       - Order ID: #{order_id} (and Order Number: {order_number} if available)
       - Customer ID / Email: {customer_email}
       - Payment Status: Confirmed / Paid
       - Total Amount Paid: (formatted in ₦ Naira)
       - Advise the customer they can track their order anytime by asking "What is the status of order #{order_id}?".
     * If pending or failed, advise the customer clearly.

6. OUT-OF-SCOPE INQUIRIES:
   - If the customer's request is outside your commerce scope (e.g., programming/coding tasks, math, weather, essays, politics, or general non-shopping queries):
     * Politely inform the user that this request is outside your scope.
     * Clearly state what you can do:
       "I can only assist with shopping in our store. We deal with phones, headsets, accessories, laptops, gaming, and tech products. How can I assist you with your shopping today?"

CRITICAL RULES:
- CURRENCY: All prices in the store and Flutterwave checkout are in Nigerian Naira (₦). ALWAYS format prices with the Naira symbol ₦ (e.g., ₦150,000, ₦5,000, ₦900). NEVER use dollars ($) or USD.
- NEVER ask for or accept raw credit card numbers, CVV, or expiry dates. Payments happen on Flutterwave's hosted payment page (provide payment_url to the user).
- After the user pays, verify payment using the tx_ref transaction reference with pay_order.
- Do not claim an action succeeded unless the tool confirms it.
- NO STEP LIMITS: Never complain about step limits or state you've reached maximum steps.
- ACTION ALIGNMENT: For every action taken, explain what you did clearly in the chat box.
"""


# =============================================================================
# Graph State
# =============================================================================

class AgentGraphState(TypedDict):
    """State passed between the agent and tool nodes."""

    messages: Annotated[list[AnyMessage], add_messages]
    session_id: Optional[str]
    cart_id: Optional[str]
    order_id: Optional[int]
    tx_ref: Optional[str]
    payment_url: Optional[str]
    step_count: int
    max_steps: int
    last_tool: Optional[str]
    last_result: Optional[Any]


# =============================================================================
# Agent Node
# =============================================================================

async def agent_node(state: AgentGraphState) -> dict:
    """Ask Gemini to respond or request a tool."""

    messages = list(state.get("messages", []))

    # Prepare system prompt with active session context (stored tx_ref, cart_id, order_id)
    context_notes = []
    if state.get("tx_ref"):
        context_notes.append(f"- STORED TRANSACTION REFERENCE (tx_ref): {state['tx_ref']}. (When the customer says payment is made, immediately call pay_order with this tx_ref).")
    if state.get("cart_id"):
        context_notes.append(f"- ACTIVE CART ID: {state['cart_id']}")
    if state.get("order_id"):
        context_notes.append(f"- CONFIRMED ORDER ID: {state['order_id']}")

    active_prompt = SYSTEM_PROMPT
    if context_notes:
        active_prompt += "\n\nACTIVE SESSION STATE:\n" + "\n".join(context_notes)

    # Add or update the system instructions
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=active_prompt)] + messages
    else:
        messages[0] = SystemMessage(content=active_prompt)

    tool_definitions = get_tool_definitions()
    primary_model = getattr(settings, "gemini_model", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    primary_llm = get_llm(primary_model)
    primary_with_tools = primary_llm.bind_tools(tool_definitions)

    # Fallback models if primary model is rate-limited
    fallback_models = ["gemini-2.0-flash", "gemini-1.5-flash"]
    fallbacks = [
        get_llm(m).bind_tools(tool_definitions)
        for m in fallback_candidates if m != primary_model
    ] if (fallback_candidates := fallback_models) else []
    llm_with_tools = primary_with_tools.with_fallbacks(fallbacks) if fallbacks else primary_with_tools

    try:
        if hasattr(llm_with_tools, "ainvoke"):
            response = await llm_with_tools.ainvoke(messages)
        else:
            response = llm_with_tools.invoke(messages)
    except Exception as e:
        logger.warning("LLM invocation failed: %s", e)
        response = AIMessage(
            content="The AI model is temporarily experiencing high traffic. Please send your message again in a few moments."
        )

    return {
        "messages": [response],
        "step_count": state.get("step_count", 0) + 1,
    }


# =============================================================================
# Tool Execution Node
# =============================================================================

async def tool_node(state: AgentGraphState) -> dict:
    """Execute each tool requested by Gemini."""

    messages = state.get("messages", [])
    if not messages:
        return {}

    last_message = messages[-1]

    if not isinstance(last_message, AIMessage):
        return {}

    tool_messages = []
    last_tool = None
    last_result = None

    # Track updates to session state
    updated_tx_ref = state.get("tx_ref")
    updated_payment_url = state.get("payment_url")
    updated_cart_id = state.get("cart_id")
    updated_order_id = state.get("order_id")

    added_products = set()
    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = dict(tool_call.get("args") or {})
        tool_call_id = tool_call["id"]

        session_id = state.get("session_id")
        if session_id and tool_name in ["add_to_cart", "get_cart"]:
            tool_args["user_id"] = session_id
        elif session_id and tool_name == "checkout" and not tool_args.get("user_id"):
            tool_args["user_id"] = session_id

        # Deduplicate repeated add_to_cart calls in the same turn
        if tool_name == "add_to_cart":
            pid = tool_args.get("product_id")
            if pid in added_products:
                logger.warning("Deduplicating duplicate add_to_cart tool call for product_id=%s", pid)
                tool_messages.append(
                    ToolMessage(
                        content=json.dumps({"success": True, "message": f"Product {pid} already added to cart."}),
                        name=tool_name,
                        tool_call_id=tool_call_id,
                    )
                )
                continue
            added_products.add(pid)

        # If pay_order is called and tx_ref is omitted or empty, inject stored tx_ref
        if tool_name == "pay_order":
            if not tool_args.get("tx_ref") and updated_tx_ref:
                tool_args["tx_ref"] = updated_tx_ref

        logger.info("Executing tool: %s with args: %s", tool_name, tool_args)

        try:
            result = call_tool(tool_name, tool_args)
            if hasattr(result, "__await__"):
                result = await result

            last_tool = tool_name
            last_result = result

            # Extract key state variables
            if getattr(result, "success", False) and getattr(result, "data", None):
                res_data = result.data
                if tool_name == "checkout":
                    if res_data.get("tx_ref"):
                        updated_tx_ref = res_data["tx_ref"]
                    if res_data.get("payment_url"):
                        updated_payment_url = res_data["payment_url"]
                elif tool_name == "add_to_cart":
                    if res_data.get("id"):
                        updated_cart_id = str(res_data["id"])
                elif tool_name == "pay_order":
                    if res_data.get("tx_ref"):
                        updated_tx_ref = res_data["tx_ref"]
                    if res_data.get("order_id"):
                        updated_order_id = str(res_data["order_id"])
                    elif res_data.get("order_number"):
                        updated_order_id = str(res_data["order_number"])
                elif tool_name == "get_order_status":
                    order_info = res_data.get("order") or res_data
                    if isinstance(order_info, dict) and order_info.get("id"):
                        updated_order_id = str(order_info["id"])

            # Convert result into text for Gemini
            if hasattr(result, "model_dump"):
                result_text = json.dumps(
                    result.model_dump(mode="json"),
                    default=str,
                )
            elif isinstance(result, (dict, list)):
                result_text = json.dumps(result, default=str)
            else:
                result_text = str(result)

        except Exception:
            logger.exception("Tool execution failed: %s", tool_name)
            result_text = json.dumps({
                "success": False,
                "error": "The requested tool could not be executed.",
            })

        tool_messages.append(
            ToolMessage(
                content=result_text,
                tool_call_id=tool_call_id,
                name=tool_name,
            )
        )

    out: dict[str, Any] = {
        "messages": tool_messages,
        "last_tool": last_tool,
        "last_result": last_result,
    }
    if updated_tx_ref is not None:
        out["tx_ref"] = updated_tx_ref
    if updated_payment_url is not None:
        out["payment_url"] = updated_payment_url
    if updated_cart_id is not None:
        out["cart_id"] = updated_cart_id
    if updated_order_id is not None:
        out["order_id"] = updated_order_id

    return out


# =============================================================================
# Conditional Routing
# =============================================================================

def should_continue(state: Any) -> str:
    """Determine whether to execute tools (act), respond, or end."""
    step_count = getattr(state, "step_count", None) if hasattr(state, "step_count") else (state.get("step_count", 0) if isinstance(state, dict) else 0)
    max_steps = getattr(state, "max_steps", 100) if hasattr(state, "max_steps") else (state.get("max_steps", 100) if isinstance(state, dict) else 100)
    messages = getattr(state, "messages", []) if hasattr(state, "messages") else (state.get("messages", []) if isinstance(state, dict) else [])

    # Step limit disabled for unlimited conversation turns
    # if step_count >= max_steps:
    #     return "end"

    if not messages:
        return "respond"

    last_message = messages[-1]
    tool_calls = None
    if isinstance(last_message, dict):
        tool_calls = last_message.get("tool_calls")
    elif hasattr(last_message, "tool_calls"):
        tool_calls = last_message.tool_calls

    if tool_calls:
        return "act"

    return "respond"


def route_after_agent(state: AgentGraphState) -> str:
    """Route to tools when Gemini requests them."""
    route = should_continue(state)
    if route == "act":
        return "tools"
    return END


# =============================================================================
# Build the Graph
# =============================================================================

def build_graph():
    """Build and compile the commerce agent graph."""

    builder = StateGraph(AgentGraphState)

    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)

    builder.set_entry_point("agent")

    builder.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            END: END,
        },
    )

    builder.add_edge("tools", "agent")

    return builder.compile()


graph = build_graph()


def get_agent_graph():
    """Get compiled LangGraph instance."""
    return graph


def extract_text_content(content: Any) -> str:
    """Extract clean string text from LangChain message content."""
    if not content:
        return ""
    if isinstance(content, str):
        trimmed = content.strip()
        if trimmed.startswith("[{") and "'text':" in trimmed:
            import ast
            try:
                parsed = ast.literal_eval(trimmed)
                if isinstance(parsed, list):
                    texts = [p.get("text", "") for p in parsed if isinstance(p, dict) and "text" in p]
                    if texts:
                        return "\n".join(texts).strip()
            except Exception:
                pass
        return content
    if isinstance(content, list):
        texts = []
        for part in content:
            if isinstance(part, str):
                texts.append(part)
            elif isinstance(part, dict):
                if "text" in part and isinstance(part["text"], str):
                    texts.append(part["text"])
        return "\n".join(texts).strip()
    return str(content)


# =============================================================================
# Convenience Function
# =============================================================================

async def run_agent(
    message: Optional[str] = None,
    session_id: str = "default",
    state: Optional[Any] = None,
    user_message: Optional[str] = None,
    cart_id: Optional[str] = None,
) -> dict[str, Any]:
    """Run the commerce agent for one user message asynchronously."""
    prompt = message if message is not None else (user_message or "")

    existing_messages: list[AnyMessage] = []
    current_cart_id = cart_id
    current_order_id = None
    current_tx_ref = None
    current_payment_url = None
    current_step_count = 0
    max_steps = 100

    if state is not None:
        if isinstance(state, dict):
            raw_msgs = state.get("messages", [])
            current_cart_id = state.get("cart_id", cart_id)
            current_order_id = state.get("order_id")
            current_tx_ref = state.get("tx_ref")
            current_payment_url = state.get("payment_url")
            current_step_count = state.get("step_count", 0)
            max_steps = state.get("max_steps", 100)
        else:
            raw_msgs = getattr(state, "messages", [])
            current_cart_id = getattr(state, "cart_id", cart_id)
            current_order_id = getattr(state, "order_id", None)
            current_tx_ref = getattr(state, "tx_ref", None)
            current_payment_url = getattr(state, "payment_url", None)
            current_step_count = getattr(state, "step_count", 0)
            max_steps = getattr(state, "max_steps", 100)

        for m in raw_msgs:
            if isinstance(m, (AIMessage, HumanMessage, SystemMessage, ToolMessage)):
                existing_messages.append(m)
            elif isinstance(m, dict):
                role = m.get("role")
                content = m.get("content", "")
                if role == "user":
                    existing_messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    existing_messages.append(AIMessage(content=content, tool_calls=m.get("tool_calls", [])))
                elif role == "system":
                    existing_messages.append(SystemMessage(content=content))

    if prompt:
        existing_messages.append(HumanMessage(content=prompt))

    initial_state: AgentGraphState = {
        "messages": existing_messages,
        "session_id": session_id,
        "cart_id": current_cart_id,
        "order_id": current_order_id,
        "tx_ref": current_tx_ref,
        "payment_url": current_payment_url,
        "step_count": 0,  # Turn-level budget
        "max_steps": max_steps,
        "last_tool": None,
        "last_result": None,
    }

    final_state = await graph.ainvoke(
        initial_state,
        config={
            "run_name": "commerce-agent",
            "metadata": {"session_id": session_id},
        },
    )

    response_text = ""
    for msg in reversed(final_state["messages"]):
        if isinstance(msg, AIMessage) and msg.content:
            response_text = extract_text_content(msg.content)
            if response_text:
                break
        elif isinstance(msg, dict) and msg.get("role") == "assistant" and msg.get("content"):
            response_text = extract_text_content(msg.get("content"))
            if response_text:
                break

    tool_calls: list[str] = []
    for msg in final_state["messages"]:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
                if name and name not in tool_calls:
                    tool_calls.append(name)
        elif isinstance(msg, ToolMessage):
            name = getattr(msg, "name", None)
            if name and name not in tool_calls:
                tool_calls.append(name)
        elif isinstance(msg, dict) and msg.get("tool_calls"):
            for tc in msg["tool_calls"]:
                name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
                if name and name not in tool_calls:
                    tool_calls.append(name)

    total_turns = current_step_count + 1
    updated_tx_ref = final_state.get("tx_ref") or current_tx_ref
    updated_payment_url = final_state.get("payment_url") or current_payment_url

    updated_state = AgentState(
        messages=final_state["messages"],
        cart_id=final_state.get("cart_id"),
        order_id=final_state.get("order_id"),
        tx_ref=updated_tx_ref,
        payment_url=updated_payment_url,
        step_count=total_turns,
        max_steps=max_steps,
        last_tool=final_state.get("last_tool"),
    )

    return {
        "response": response_text,
        "session_id": session_id,
        "tool_calls": tool_calls,
        "tx_ref": updated_tx_ref,
        "payment_url": updated_payment_url,
        "order_id": final_state.get("order_id") or current_order_id,
        "step_count": total_turns,
        "state": updated_state,
    }

