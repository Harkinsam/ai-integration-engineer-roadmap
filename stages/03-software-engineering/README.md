# Stage 3 — Software engineering fundamentals

**Roadmap:** Delivers the **Stage 3** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (real PSP integration in test mode + refactor + system thinking).

## Purpose

Evolve Stage 2’s working API into a maintainable service with clearer architecture, stronger observability, and reliable payment/event handling.

## Product slice (commerce assistant)

Build on Stage 2 by integrating **one real payment provider in test/sandbox** (Stripe or Flutterwave) behind your payment adapter, then refactor for clarity:

- Catalog, cart/checkout, payments, orders/fulfillment separated into clear modules.
- Payment confirmation flow handles retries and avoids double-processing.
- Webhook verification point is documented (signature verification strategy).

See [product vision](../../docs/PRODUCT_VISION.md).

## Learning objectives

- Apply modular design boundaries in a growing backend.
- Add operational logging around checkout/payment/webhooks.
- Practice system-design reasoning: retries, idempotency, out-of-order events.

## What you will produce (deliverables)

- Refactored package layout under `src/mentorship_lab/` (including `payments` service/module).
- Real PSP test-mode integration for one provider:
  - **Stripe:** `sk_test_...`, test cards, optional Stripe CLI webhooks.
  - **Flutterwave:** sandbox keys and test flow.
- [`design-notes.md`](design-notes.md) with flow diagram (catalog ↔ checkout ↔ PSP ↔ orders) and idempotency decisions.
- Two operational signals documented in this README (e.g. payment confirmation lag, webhook signature failures).

## Practice

- Preserve or improve tests while refactoring.
- Add one idempotency guard (event-id uniqueness, idempotency key, or equivalent).
- Never log PAN/CVV/secrets.

## Definition of done

- [ ] One real PSP integrated in **test/sandbox mode** through your adapter
- [ ] Architecture sketch in [`design-notes.md`](design-notes.md) includes webhook + idempotency flow
- [ ] Logging covers checkout, payment transition, and webhook outcomes
- [ ] Tests cover success + duplicate/failed payment event behavior (mock where needed)

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **Modularity** | Catalog/payments/orders responsibilities are clear |
| **PSP integration** | Test-mode provider flow works and is documented |
| **Observability** | Logs help diagnose pay/webhook issues without leaking secrets |
| **System thinking** | `design-notes.md` explains retries/idempotency tradeoffs |
| **Tests** | Critical payment paths and edge cases are covered |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- One real PSP test/sandbox flow works through the adapter.
- `design-notes.md` explains architecture and idempotency/webhook approach.

### Excellence criteria (job-ready signal)

- Module boundaries are clean and easy to extend.
- Observability makes payment/debug scenarios straightforward.
- Tests cover meaningful failure/retry paths, not just success.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
