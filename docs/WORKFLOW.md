# Mentee & mentor workflow

All work happens in **your own GitHub repository**—the one **you** created from the template (e.g. **Use this template**). Your `origin` remote points to **that** repo, not the public template.

**Do not** open pull requests against the template for track work. Merge only into **your repo’s `main`**.

For the shared process in one place, follow the steps below. Per-stage goals and rubrics live in [`stages/`](../stages/)—use them for **self-check**; involve your mentor when you want a second opinion. The **whole product** narrative is in [`PRODUCT_VISION.md`](PRODUCT_VISION.md).

---

## Mentee: typical stage cycle

1. **Orient** — Open the current [`stages/<stage>/README.md`](../stages/). Read **Purpose**, **Deliverables**, and **Definition of done**.
2. **Branch** — From up-to-date `main` (`git pull origin main`), create `feature/stage-NN-short-description`.
3. **Implement** — Change **`src/mentorship_lab/`** and **`tests/`** as needed. Keep application logic out of `stages/` (curriculum only).
4. **Local quality bar** — Run `ruff check src tests` and `pytest` (same as CI). Fix failures before opening a PR.
5. **Document progress** — Update that stage’s **Definition of done** checkboxes (and any short “what I built” notes the stage asks for).
6. **Open a PR** — In **your** repo: base = **`main`**, head = your feature branch. Title mentions the stage (e.g. `Stage 2: CRUD API`). Describe how you met **Definition of done**. **Do not** target the template repo.
7. **CI** — Wait for GitHub Actions on **your** repo. Fix red CI before merge.
8. **Review (optional)** — If your mentor is a **collaborator**, request their review. If you are working solo, you may **self-merge** once CI is green and you are satisfied with the rubric. When unsure, ask your mentor and share the PR link.
9. **Merge** — Merge into **your** `main` (squash or merge—pick a habit and keep it). Delete the feature branch.
10. **Sign-off** — Fill **Mentor sign-off** when a mentor participated in that stage; if you completed it independently, note that in the table or leave mentor fields blank per your program’s rules.
11. **Next stage** — Repeat from step 1.

---

## Rules of thumb

- Secrets: use `.env` (gitignored) and update `env.example` with dummy keys only—never commit real credentials. **Payment:** only **test/sandbox** keys (`sk_test_...`, Flutterwave test secrets); never live production keys.
- Do not force-push to `main` unless you know what you are doing.
- Stuck for more than a day or two—message your mentor with what you tried and a link to your branch or PR.

---

## Mentors (when helping)

See [MENTOR_REVIEW.md](MENTOR_REVIEW.md).
