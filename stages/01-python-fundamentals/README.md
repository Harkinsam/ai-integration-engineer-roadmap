# Stage 1 — Python & programming fundamentals

**Roadmap:** Delivers the **Stage 1** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (pure-Python commerce domain—no HTTP, no payment provider yet).

## Purpose

Build a reliable base in Python and professional habits (IDE, Git, tests) so later stages can focus on integration instead of language friction.

## Product slice (commerce assistant)

Implement **core domain logic** for the [product vision](../../docs/PRODUCT_VISION.md) **without HTTP**: pretend you have in-memory product rows and cart lines—functions your Stage 2 API will later call or mirror.

Suggested scope (pick a coherent subset; at minimum cover **search + money math**):

- **Catalog helpers:** search/filter products by keyword, category, or price band (list of dicts or small dataclasses in tests is fine).
- **Recommendation stub:** rank or score products with simple rules (e.g. prefer higher “rating,” lower price, in-stock flag)—not ML yet.
- **Cart / order math:** line subtotals, tax or shipping stub, **order total in minor units** (e.g. cents)—the same discipline PSPs expect later; validate empty cart or negative quantities.

Name modules clearly (e.g. `catalog.py`, `cart.py`, `pricing.py`) under `src/mentorship_lab/` so Stage 2 can import or replace internals.

## Learning objectives

- Use Python fluently: syntax, control flow, collections, functions, classes, basic algorithms.
- Work comfortably in an IDE and with **Git/GitHub** (branch, commit, PR in **your** repo—see [WORKFLOW.md](../../docs/WORKFLOW.md)).
- Debug with a debugger; handle errors intentionally; write **pytest** tests.

## What you will produce (deliverables)

- One or more **pure-Python** modules under `src/mentorship_lab/` implementing catalog/cart/pricing **behavior** for the commerce assistant.
- **Unit tests** in `tests/unit/` with meaningful edge cases (empty search, invalid qty, boundary prices).
- A short note in **this** README in **What I built** (2–4 sentences) tying your functions to the product vision.

## Practice (incremental)

1. Model a tiny in-memory **Product** shape (id, title, category, price_cents, in_stock, optional tags).
2. Implement search + at least one **recommendation** or ranking function.
3. Implement cart totals and one **validation** rule (raise or return a result type—be consistent).
4. Use branches and small commits; open a PR into **your** `main` per [WORKFLOW.md](../../docs/WORKFLOW.md).

## Definition of done

- [ ] `pip install -e ".[dev]"` and `pytest` pass locally
- [ ] At least **3 unit tests** beyond the sample health tests for **your** commerce helpers
- [ ] `ruff check src tests` passes
- [ ] “What I built” (below) is filled in

## Map to repo

Use `tests/unit/` and `src/mentorship_lab/` only for this stage; HTTP and payment providers start in Stage 2.

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **Correctness** | Catalog/cart rules behave as intended; edge cases handled or documented |
| **Tests** | Tests are specific, readable, and fail for the right reasons |
| **Git & workflow** | Branch/PR follows [WORKFLOW.md](../../docs/WORKFLOW.md); CI green |
| **Code quality** | Clear naming; no avoidable noise; ruff-clean |
| **Documentation** | “What I built” explains how this ties to the commerce assistant |

## What I built

*(Mentee: replace with 2–4 sentences.)*

-

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- Core Python commerce helpers are correct and tested.
- Code is readable, lint-clean, and committed through a clear PR.

### Excellence criteria (job-ready signal)

- Edge cases are handled thoughtfully (not just happy path).
- Tests are high-signal (clear naming, strong assertions, useful failures).
- Small, well-explained design choices are documented in **What I built**.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
