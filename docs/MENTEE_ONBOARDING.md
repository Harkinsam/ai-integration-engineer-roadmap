# Mentee onboarding

You **create and own** your repo from the template—this is part of the practice (GitHub, naming, visibility, secrets). Ask your mentor **occasionally** when you are stuck; they are not expected to provision infrastructure for you unless your program agrees otherwise.

## Create your repo (default)

1. Open the **template** repo your mentor shared (Spreadlove / track canonical URL).
2. Use **“Use this template”** (or **Fork**, if that is how your cohort runs it) to create a **new repository under your GitHub account** (or an org you control).
3. Clone **your** new repo (your `git remote origin` should point at **that** repo, not the template).
4. Never commit secrets—use `.env` (gitignored) and [`../env.example`](../env.example) for placeholder variable names only. Payment: **Stripe test** or **Flutterwave sandbox** keys only—never live keys.

Then follow [**WORKFLOW.md**](WORKFLOW.md), skim [**PRODUCT_VISION.md**](PRODUCT_VISION.md) so you see the whole commerce-assistant goal, and start at [`../stages/01-python-fundamentals/README.md`](../stages/01-python-fundamentals/README.md).

## Optional — someone else creates the repo for you

Some orgs still run a script to mint a private repo (e.g. under a company org). If your mentor says they did this for you, they will send a **clone URL**. Your workflow is the same after clone: all branches and PRs stay in **your** copy, not in the template.

## After clone

1. [`../stages/README.md`](../stages/README.md) — ordered list of stages.
2. [**WORKFLOW.md**](WORKFLOW.md) — branches, PRs, and merges on **your** `main`.
3. **Mentor support:** optional. Add them as a **collaborator** only if you want **on-PR reviews** in GitHub; otherwise you can self-merge when CI is green and ping them with a link or questions when you need help.

## Habits

- Keep **`main`** shippable; use **feature branches** per stage milestone.
- Open a PR when a stage’s **Definition of done** is complete; CI must be green before merge.
- Check off items in each stage `README.md` and commit those updates (good history).

Optional: issue labels (`stage-01`, …) if you like organizing work in GitHub Issues.
