# AI System Integration Engineer — Mentorship Track

This template was created by [Ifeoluwa Clement](https://www.linkedin.com/in/ifeoluwa-clement-babalola/) for **Spreadlove mentorship**.

You build **one product** end to end: a **commerce assistant** (chatbot) that can **search/recommend products**, **check out** with **Stripe test mode or Flutterwave sandbox** (**no real money**—test keys only), and **track order fulfillment**—see [`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md). Each **stage** adds another slice of that system; the repo also teaches Python, APIs, DevOps, RAG, and agents—with **CI (lint + tests)** from day one.

**Repos:** This is the **template** everyone copies. Each **mentee** creates **their own** GitHub repo from it (e.g. **Use this template**). All work—branches and PRs—merges into **the mentee’s `main`**, not into this template. See [`docs/WORKFLOW.md`](docs/WORKFLOW.md).

## Quick start (mentee)

1. On GitHub: **Use this template** (or fork) → create **your** repo → copy the clone URL.
2. Locally:

```bash
git clone <your-repo-url>
cd <your-repo-directory>
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
ruff check src tests
pytest
```

3. Read [`docs/MENTEE_ONBOARDING.md`](docs/MENTEE_ONBOARDING.md) and start at [`stages/README.md`](stages/README.md).

Mentors **do not** need to create your repo; ask them **occasionally** when you need guidance.

## Optional — mentor automation script

If an org wants to batch-create repos (e.g. private under one org), a maintainer can use the GitHub CLI from a checkout of this template:

```bash
./scripts/create_mentee_repository.sh my-org alice-smith-integration-track
```

See [`scripts/create_mentee_repository.sh`](scripts/create_mentee_repository.sh). This is **not** required for the default self-service flow.

## Docs

| Doc | Audience |
|-----|----------|
| [`docs/WORKFLOW.md`](docs/WORKFLOW.md) | Mentees: branch → PR → merge on **your** repo |
| [`docs/MENTOR_REVIEW.md`](docs/MENTOR_REVIEW.md) | Mentors: when asked to review |
| [`docs/MENTEE_ONBOARDING.md`](docs/MENTEE_ONBOARDING.md) | Creating **your** repo from the template |
| [`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md) | Commerce assistant roadmap + **test-mode payments** rules |
| [`docs/RETROSPECTIVE.md`](docs/RETROSPECTIVE.md) | Stage 7: capstone reflection template |

## Layout

| Path | Purpose |
|------|---------|
| `stages/` | Stage briefs: objectives, deliverables, **definition of done**, **evaluation rubric** |
| `src/mentorship_lab/` | Code that grows with the track |
| `tests/unit/` | Unit tests |
| `tests/e2e/` | API tests (in-process ASGI; no separate server in CI) |
| `.github/workflows/` | CI |
| `scripts/` | Optional: batch-create repos via `gh` |

## End-to-end delivery (early stages)

- **Stages 1–2:** CI runs `ruff check` and `pytest` (unit + FastAPI in-process); keep scope beginner-friendly.
- **Stage 3+:** Add real PSP in test mode, then deployment/observability hardening.

The starter app exposes `GET /health`. Extend it toward the [product vision](docs/PRODUCT_VISION.md): catalog, cart, orders, then AI layers—each stage README says what to add next.
