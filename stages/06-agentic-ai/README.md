# Stage 6 — Agentic AI & system integration

**Roadmap:** Delivers the **Stage 6** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (agent tools → **your** APIs, **no card data in LLM**).

## Purpose

Expose the **commerce assistant** as an **agent** that **calls your own HTTP APIs** as tools—mirroring how production AI features sit on top of stable backends (including **test-mode** payments you established by Stage 3).

## Product slice (commerce assistant)

Implement flows like: *“Find running shoes under $100, add the top match to my cart, checkout, pay with the **test** flow, tell me my order id.”* via **tool calls** to catalog, cart, **payment initiation/confirmation** endpoints, and order status—never by inventing prices or card numbers in the prompt. Optional: use Stage 5 **semantic search** as one tool. Align with [product vision](../../docs/PRODUCT_VISION.md).

**Non-negotiable:** Raw card numbers, CVV, or full PSP secret payloads **do not** pass through the model. Prefer: user pays in **your UI** with Stripe Elements / Flutterwave’s client pattern, **or** agent only triggers **server-side test** payment APIs you already expose (test cards used only in controlled dev flows—not pasted into chat as real PAN).

## Learning objectives

- Agent framework (**LangGraph**, LangChain, ADK, OpenAI Agents—cohort choice).
- Tool schemas, timeouts, structured errors, **ReAct**-style loops.
- **Memory:** conversation/session vs durable cart/order ids.
- Guardrails: max steps, refusal on out-of-scope actions.

## What you will produce (deliverables)

- `POST /agent/run` (or similar) with Pydantic request/response models.
- **Tools** that wrap your backend: at minimum **search products**, **add to cart**, **checkout + pay (test mode via your API)**, **order status**.
- Diagram + narrative of tool sequence (this README or `docs/`).
- E2E test: mock LLM to force a known tool chain; plus **one** error path (invalid sku, payment failure).

## Practice

- Log tool names + latency; **never** log PAN, CVV, or secret keys.
- Document what the agent is **not** allowed to do (e.g. change prices, accept card numbers in chat).

## Definition of done

- [ ] Documented workflow showing tools ↔ your REST API (including payment)
- [ ] Happy-path agent test with mocks
- [ ] Structured error when a tool or validation fails
- [ ] README explicitly states **no raw card data** in prompts

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **Tooling** | Typed tools; map 1:1 to real endpoints |
| **Safety & limits** | Steps/timeouts; no card data in LLM path |
| **Integration** | Uses **your** commerce + **test** payment APIs |
| **Testing** | Success + failure automated |
| **Documentation** | Reviewer understands flow without live secrets |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- Agent tools correctly call backend APIs for commerce workflows.
- Safety guardrails are documented (including no raw card data in prompts).

### Excellence criteria (job-ready signal)

- Tool orchestration is robust under failures/timeouts.
- Agent behavior is observable and debuggable through logs/tests.
- Prompt + tool design minimizes hallucination and invalid actions.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
