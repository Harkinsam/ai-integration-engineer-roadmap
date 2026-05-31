# Product vision — Commerce Assistant

Throughout this track you **do not** build seven unrelated homework apps. You grow **one product** in the repo: a **conversational commerce assistant**—a chatbot-backed experience that can help users **search and discover products**, get **recommendations**, **place orders** with **real payment-provider integrations in test mode only**, and **track fulfillment** until an order is complete.

Think *lean* e-commerce + *ops transparency*: enough realism to practice APIs, data, PSP webhooks, RAG, agents, deployment, and observability—**without ever charging real money** in the default curriculum.

---

## What “done” looks like (capstone)

| Capability | User-facing behavior |
|------------|----------------------|
| **Search & browse** | Find products by text/filters; see details (price, stock, short description). |
| **Recommend** | Suggest relevant products (Stage 2 can be rule-based; later RAG/LLM improves relevance). |
| **Purchase** | Add to cart, checkout, create an order; **collect payment via [Stripe test mode](https://docs.stripe.com/test-mode) or [Flutterwave test/sandbox](https://developer.flutterwave.com/docs)**—only test keys & test instruments; **no live transactions**. |
| **Fulfillment** | Order moves through defined states (e.g. `pending` → `paid` → `processing` → `shipped` → `delivered`); user/agent can query status. |
| **Chat** | Natural-language access to the above via an agent (tools calling **your** HTTP APIs). |

---

## Payments — Stripe & Flutterwave (test / sandbox only)

| Rule | Detail |
|------|--------|
| **Providers** | Integrate **one** of: **Stripe** (test API keys, test cards) or **Flutterwave** (sandbox / test)—mentee or cohort choice. |
| **Keys** | Only **test/sandbox** secret keys in `.env`; never commit keys; never use **live** keys in this track. |
| **Money** | All charges are **zero real customer impact**; use official test card numbers from provider docs. |
| **CI** | **Mock** HTTP to PSPs in automated tests, or gate integration tests behind env flags so CI stays deterministic without secrets. |
| **Where it lands** | Stage 2 builds checkout + payment abstraction (stub/mock path first). Stage 3 requires one real provider in test/sandbox; later stages harden webhooks, idempotency, and observability. |

---

## Logical architecture (target shape)

Roughly how pieces fit—your concrete names and boundaries may vary.

```mermaid
flowchart LR
  ui[Chat_UI]
  api[FastAPI_backend]
  db[(Database)]
  psp[PSP_test_mode]
  rag[RAG_index]
  llm[LLM_optional]
  ui --> api
  api --> db
  api --> psp
  api --> rag
  rag --> llm
```

- **Core service:** REST/JSON APIs for catalog, cart, checkout, orders, fulfillment updates, payment initiation/confirmation.
- **PSP:** External **test-mode** API + optional **webhook** endpoint you expose in dev/staging (use [Stripe CLI](https://docs.stripe.com/stripe-cli) or provider tunnel locally).
- **Data:** Relational store for products, carts, orders, inventory or stock flags, **payment intent / transaction reference** (provider-specific fields).
- **RAG (later):** Product descriptions embedded for semantic search—**never** put card numbers or PSP secrets into RAG.
- **Agent (later):** Tool calls hit **your** commerce APIs; **never** send raw PAN/card data through the LLM; prefer “checkout link” / client-side tokenization patterns from the provider.

---

## Principles

1. **Business rules live in the backend** (and tests)—not only in the model prompt.
2. **Idempotency where it matters** (checkout, payment confirmation, webhooks) so double events do not double-charge or double-ship in later maturity.
3. **Secrets only in environment variables**; rotate if leaked; **test keys only** for coursework.
4. **Each stage adds a slice** that still runs and tests cleanly; early stages stay beginner-friendly: Stage 2 can ship with a payment adapter + mock/stub first, then Stage 3 adds real PSP test-mode integration.

---

## Stage map (what accumulates)

| Stage | Product slice |
|-------|----------------|
| **1** | Domain logic in **pure Python**: catalog search/filter, scoring, cart/order **money math** (minor units)—**no HTTP or PSP yet**. |
| **2** | **Persisted** APIs: products, cart, checkout → order; **payment adapter + stub/mock**; Docker + DB. |
| **3** | **Integrate one real PSP in test/sandbox** + refactor: logging, idempotency & webhook verification sketch. |
| **4** | **Ship it:** image build, deploy path, **test secrets** in CI/staging only, observability on pay + checkout paths. |
| **5** | **RAG** on product text (no payment PII in chunks). |
| **6** | **Agent** + tools to your APIs; checkout obeys **no card data in prompt**. |
| **7** | **Chat UI**, demo with **test instruments only**, monitoring, retrospective. |

Per-stage **definition of done**, rubrics, and nuance live in `stages/<nn>-…/README.md` (aligned with this doc).

---

## Naming

You may brand the app (e.g. in the UI and README). The template stays generic in code (`mentorship_lab`); renaming the package is optional and out of scope for the default track.
