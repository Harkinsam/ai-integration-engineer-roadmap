"""
Agent Router

FastAPI endpoint for the agent: POST /agent/run
"""

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from mentorship_lab.agent.graph import run_agent, get_agent_graph
from mentorship_lab.agent.schemas import AgentState

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["agent"])


# In-memory session storage (replace with Redis in production)
_sessions: dict[str, AgentState] = {}


class AgentRunRequest(BaseModel):
    """Request to run agent for one turn."""
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    session_id: Optional[str] = Field(default=None, max_length=100, description="Conversation session ID (auto-generated if omitted)")
    reset: bool = Field(default=False, description="Reset session state")


class AgentRunResponse(BaseModel):
    """Response from agent run."""
    response: str = Field(..., description="Agent's natural language response")
    session_id: str = Field(..., description="Session ID")
    tool_calls: list[str] = Field(default_factory=list, description="Tools called this turn")
    step_count: int = Field(default=0, description="Total steps in this session")
    tx_ref: Optional[str] = Field(default=None, description="Active transaction reference")
    payment_url: Optional[str] = Field(default=None, description="Active payment URL")
    order_id: Optional[str] = Field(default=None, description="Confirmed order ID")
    state: dict = Field(..., description="Full agent state (for debugging)")



@router.post(
    "/run",
    response_model=AgentRunResponse,
    summary="Run agent for one conversation turn",
    description="""
Run the commerce assistant agent for one turn.

The agent can:
- Search products: "Find waterproof hiking boots under $150"
- Add to cart: "Add the first result to my cart"
- Checkout: "Checkout my cart"
- Pay: "Pay with test card pm_card_visa"
- Check status: "What's the status of order 123?"

Sessions maintain state across turns (cart, order ID, history).
""",
)
async def run_agent_endpoint(request: AgentRunRequest) -> AgentRunResponse:
    """
    Execute one agent turn.

    Maintains conversation state per session_id. Auto-generates a session_id if none is provided.
    """
    session_id = request.session_id or f"sess_{uuid.uuid4().hex[:12]}"
    logger.info("Agent run: session=%s message='%s...'", session_id, request.message[:50])

    # Get or create session state
    if request.reset or session_id not in _sessions:
        state = AgentState()
        logger.info("New session: %s", session_id)
    else:
        state = _sessions[session_id]
        logger.info("Resuming session: %s (step=%d)", session_id, state.step_count)

    try:
        # Run agent
        result = await run_agent(
            message=request.message,
            session_id=session_id,
            state=state,
        )

        # Store updated state
        _sessions[session_id] = result["state"]

        return AgentRunResponse(
            response=result["response"],
            session_id=session_id,
            tool_calls=result["tool_calls"],
            step_count=result["step_count"],
            tx_ref=result.get("tx_ref"),
            payment_url=result.get("payment_url"),
            order_id=result.get("order_id"),
            state=result["state"].model_dump() if hasattr(result["state"], "model_dump") else result["state"],
        )

    except Exception as e:
        logger.exception("Agent run failed for session %s: %s", request.session_id, e)
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


@router.get(
    "/session/{session_id}",
    summary="Get agent session state",
    description="Retrieve current session state for debugging.",
)
async def get_session(session_id: str) -> dict:
    """Get session state."""
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    state = _sessions[session_id]
    return state.model_dump() if hasattr(state, "model_dump") else state


@router.delete(
    "/session/{session_id}",
    summary="Delete agent session",
    description="Clear session state.",
)
async def delete_session(session_id: str) -> dict:
    """Delete session."""
    if session_id in _sessions:
        del _sessions[session_id]
    return {"status": "deleted", "session_id": session_id}


@router.get(
    "/health",
    summary="Agent health check",
)
async def agent_health() -> dict:
    """Health check for agent service."""
    graph = get_agent_graph()
    return {
        "status": "ok",
        "active_sessions": len(_sessions),
        "graph_compiled": graph is not None,
    }