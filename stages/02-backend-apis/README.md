# Stage 2 — Backend development (APIs & databases)

**Roadmap:** Delivers the **Stage 2** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (persisted commerce API + beginner-friendly payment foundation).

## Purpose

Turn Stage 1 domain logic into a real backend: REST endpoints + persistence + tests. Payment complexity stays light here; you build the foundation that Stage 3 hardens with real PSP integration.

## Product slice (commerce assistant)

Implement the **HTTP + DB layer** for the [product vision](../../docs/PRODUCT_VISION.md) with a minimal happy path:

| Area | Suggested routes (examples—your paths may differ) |
|------|---------------------------------------------------|
| **Catalog** | List/search products; get product by id |
| **Cart** | Add/update lines for a session or user id (start simple: `cart_id`) |
| **Checkout** | Create an **order** from cart (totals aligned with Stage 1 money math) |
| **Payment (foundation)** | Provide a payment service abstraction + endpoint (e.g. `POST /orders/{id}/pay`) that can run with **stub/mock** mode |
| **Fulfillment** | Basic status lifecycle (e.g. `pending` → `paid` → `processing`) |

## Difficulty ramp (important)

Stage 2 has two tracks so novices can progress safely:

- **Core path (required):** payment adapter interface + mock/stub implementation, clean API contracts, deterministic tests.
- **Stretch path (optional):** connect one real provider in **test mode** (Stripe or Flutterwave). If you skip this now, do it in Stage 3.

## Learning objectives

- Build APIs with **FastAPI** (or mentor-approved framework).
- Design basic HTTP contracts, validation, and error responses.
- Use a relational DB with schema for `products`, `orders`, `order_items` (and optionally a payment reference field).
- Run app + DB locally with Docker/Compose.

## What you will produce (deliverables)

- Persisted resources for catalog, cart/checkout, and orders.
- Payment **foundation** endpoint wired to a provider abstraction (`stub/mock` implementation required).
- **E2E** tests: cart → checkout → pay (mock) → order transition; plus one error path.
- `Dockerfile` + optional `compose.yaml`; document env vars in [`env.example`](../../env.example).
- “How to run API + DB locally” in this README.

## Tools

Postman or curl, Docker, Git—see [WORKFLOW.md](../../docs/WORKFLOW.md).

## Practice (incremental)

1. Start from `src/mentorship_lab/main.py`; split into `routers/`, `services/`, `models/` as needed.
2. Add migrations (Alembic) or a clear `schema.sql`.
3. Keep secrets out of Git; use `.env` only.
4. (Optional stretch) Plug in Stripe test mode or Flutterwave sandbox behind your adapter.

## Definition of done

- [ ] **Products** + **orders** are persisted (beyond `/health`)
- [ ] Checkout creates an order and payment endpoint updates state through the adapter contract
- [ ] `tests/e2e/` covers happy path + one structured error path
- [ ] `Dockerfile` builds; optional `compose.yaml` for app + DB
- [ ] This README explains local run steps and adapter mode (stub vs provider)

## Stretch goal (optional in Stage 2)

- [ ] Integrate **either** Stripe test mode **or** Flutterwave sandbox with documented setup

## Map to repo

Extend `tests/e2e/test_api_e2e.py` or add `tests/e2e/test_commerce_*.py`.

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **API design** | REST-ish routes; clear validation/errors |
| **Persistence** | Schema supports catalog/cart/order flow |
| **Payment foundation** | Adapter abstraction exists; stub/mock flow works |
| **Tests** | E2E deterministic in CI |
| **Security hygiene** | Secrets only in env; no sensitive logging |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- Persisted catalog/cart/order APIs work reliably.
- Payment adapter/stub flow is implemented and tested in CI.

### Excellence criteria (job-ready signal)

- API contracts are consistent and easy to consume.
- Error responses are structured and useful for clients.
- Optional stretch (real test-mode PSP) is integrated cleanly behind the adapter.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
