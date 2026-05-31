# Stage 7 — Projects, specialization & continuous learning

**Roadmap:** Delivers the **Stage 7** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (demo-grade assistant + **test payments only**).

## Purpose

Ship the **commerce assistant** as a **demo-grade product**: chat surface, deployed backend (agent/RAG if built), observability, and honest reflection.

## Product slice (commerce assistant)

End state matches [product vision](../../docs/PRODUCT_VISION.md): a **chat UI** (Streamlit or similar) talking to your **agent** (or thin orchestration) that drives **search, recommendations, checkout, Stripe/Flutterwave test payment, and order status** via your APIs.

**Demo rules:** Use **only** provider **test** cards / sandbox instruments; state clearly in README and demo script that **no real money** moves. Link to provider testing docs (Stripe / Flutterwave).

## Learning objectives

- Demo others can access (URL) **or** high-quality recording + reproducible `docker compose up` path.
- Monitoring/alerting tied to **payment failures**, **webhook errors**, **5xx**, or queue depth if async.
- Communicate tradeoffs and next steps like you would in a hiring interview.

## What you will produce (deliverables)

- **Chat UI** wired to `POST /agent/run` (or streaming equivalent).
- Deployment consistent with Stage 4; **test** PSP keys only in hosting secrets.
- Tag **`v1.0.0-mentee-project`** when demo-ready.
- [`../docs/RETROSPECTIVE.md`](../docs/RETROSPECTIVE.md): learnings, **three** improvements (e.g. live PSP with PCI scope, 3DS, fraud, inventory reservation).
- Root [`README.md`](../../README.md): **Capabilities** bullets + demo link + **“test payments only”** disclaimer.

## Practice

- Run a full scripted demo: search → cart → **test** pay → show **paid** order + fulfillment query.
- Optional: short Loom or blog linked from README.

## Definition of done

- [ ] Demo URL **or** recording + documented local/stack path
- [ ] Monitoring/alerting story covers **checkout + webhooks** at a basic level
- [ ] Retrospective + three improvements
- [ ] Root README describes the assistant **and** test-only payments for strangers in ~30 seconds

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **End-to-end demo** | Chat drives real backend; **test** payment succeeds per docs |
| **Reliability story** | Concrete metrics/alerts (pay path, not generic) |
| **Engineering maturity** | CI, **test** secrets, deploy hygiene |
| **Reflection** | Retrospective shows insight + backlog |
| **Communication** | README / vision aligned; no ambiguity about live vs test money |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- End-to-end demo works with test-only payments.
- Retrospective documents clear next improvements.

### Excellence criteria (job-ready signal)

- Demo narrative is crisp for both technical and non-technical audiences.
- Reliability story includes concrete metrics/alerts and failure handling.
- README and project docs are portfolio-quality and recruiter-friendly.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
