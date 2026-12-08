"""
Agent Package

Agentic AI module for commerce assistant.

Components:
- schemas: Pydantic models for tools, state, and I/O
- client: HTTP client for backend API calls
- tools: Tool implementations wrapping commerce APIs
- graph: LangGraph ReAct agent with state management
- router: FastAPI endpoint POST /agent/run

Usage:
    from mentorship_lab.agent import router as agent_router
    app.include_router(agent_router)

Environment:
    LLM_PROVIDER=ollama|groq|openai
    OLLAMA_MODEL=llama3.1
    GROQ_API_KEY=...
    OPENAI_API_KEY=...
"""

from mentorship_lab.agent.router import router as agent_router

__all__ = ["agent_router"]