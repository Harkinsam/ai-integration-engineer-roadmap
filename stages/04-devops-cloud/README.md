# Stage 4 — DevOps, cloud & monitoring

**Roadmap:** Delivers the **Stage 4** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (ship + observe commerce after Stage 3 PSP integration).

## Purpose

Ship and operate the **commerce assistant backend** the way integrated teams do: **containers**, **pipelines**, **cloud**, and **observability**—with **test-only payment** configuration in deployed environments.

## Product slice (commerce assistant)

Your running system should be something you could demo: API + DB + **Stripe test / Flutterwave sandbox** endpoints reachable from your deployment or tunneled webhooks. See [product vision](../../docs/PRODUCT_VISION.md). Observability must cover **checkout, payment confirmation, and webhook** paths (e.g. log fields: `order_id`, `payment_intent_id` / provider txn id, webhook delivery result).

**Secrets:** Store **only test/sandbox** PSP keys in staging (e.g. GitHub Actions secrets, cloud secret manager). Document how to rotate; **never** provision live keys for coursework.

## Learning objectives

- **Docker** images; **Kubernetes** or **ECS** concepts.
- Deploy to **AWS/Azure/GCP** or mentor-provided hosting.
- **CI/CD** beyond unit tests: image build, optional deploy; **encrypted secrets** for `DATABASE_URL` and **test** PSP keys when needed.
- **IaC** scaffold or documented manual infra.
- **Metrics/logs/traces** with hooks on payment-related handlers.

## What you will produce (deliverables)

- Workflow(s) under `.github/workflows/` for **build** (and optional **deploy**); use `workflow_dispatch` when cloud credentials are not always available.
- Documented path: clone → env → run **or** URL of staging deployment; include **how webhooks** reach your app (public URL, Stripe CLI in dev, etc.).
- Runbook notes **here**: health check, rollback, **“payments failing”** triage (provider status page, signature failures, id mismatch).

## Practice

1. Tag images with git SHA or semver for traceability.
2. Ensure `DATABASE_URL` and **test** PSP vars are documented; never print them in logs.

## Definition of done

- [ ] Container image builds in CI or documented one-liner
- [ ] Deployment path documented (staging URL or reproducible compose on a VM)
- [ ] One observability hook tied to **checkout or payment** traffic
- [ ] This README states where **test** PSP secrets live for staging (not in Git)

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **Reproducibility** | Another engineer can run or find the deployed API |
| **CI/CD** | Pipeline matches how you ship; secrets not in repo |
| **Operations** | Rollback + payment failure triage hints |
| **Observability** | Pay/checkout visible in logs/metrics/traces |
| **Security** | Test keys only; least privilege; no leaked secrets |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- Build/deploy path is documented and reproducible.
- Test-only secrets handling is clearly described and safe.

### Excellence criteria (job-ready signal)

- CI/CD flow is dependable and understandable by another engineer.
- Observability ties directly to checkout/payment health.
- Runbook guidance helps diagnose and recover from failures quickly.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
