# Mentor review guide

Mentees are expected to **run their own repo** (create from template, PRs, merges). You support **when they ask**—not by default owning their GitHub setup.

## Where reviews happen

- Only if they want on-platform review: the **mentee’s** repo and **their** pull request.
- The **template** repo is **not** where track submissions go.
- **Collaborator** access is optional: add yourself only if they want **Approve** / review requests in GitHub. Otherwise they may share a PR link or patch for informal feedback.

## Review order (when you are reviewing a PR)

1. **First pass:** Is GitHub Actions **green**? Does the PR description tie **Definition of done** to evidence?
2. **Second pass:** Spot-check `src/` and **tests**—new behavior, errors, boundaries (auth, DB, external calls).
3. **Third pass:** Use that stage’s **Evaluation rubric** (`stages/<stage>/README.md`). Comment tied to rubric rows.

## Outcome

- **Approve** (if you have the permission and they asked for sign-off) when feedback is addressed, rubric **Meets** or agreed bar, CI green.
- **Request changes** with a short checklist—not vague “improve this.”

## What we are not doing

- Line-by-line reading of every file unless the stage demands it.
- Approving with red CI.

## Sign-off convention

Agree per mentee: **Mentor sign-off** in the stage README can reflect **your** review, or they note **self-completed** if your program allows.
