#!/usr/bin/env bash
# Optional: batch-create a mentee repo (e.g. under an org). Default track flow is
# mentee self-service: GitHub "Use this template" → clone their repo.
# Usage: ./scripts/create_mentee_repository.sh <org-or-username> <repo-name>
# Requires: gh CLI authenticated (gh auth login), git, bash

set -euo pipefail

ORG="${1:-}"
REPO="${2:-}"

if [[ -z "$ORG" || -z "$REPO" ]]; then
  echo "Usage: $0 <org-or-username> <repo-name>" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Export current template (tracked files only) into a clean tree
git -C "$ROOT" archive --format=tar HEAD 2>/dev/null | tar -x -C "$TMP" || {
  echo "Warning: not a git repo or no commits yet; copying files without git archive." >&2
  rsync -a --exclude='.git' "$ROOT/" "$TMP/"
}

cd "$TMP"
git init -b main
git add -A
git commit -m "Initial mentee scaffold: AI integration engineer track"

gh repo create "${ORG}/${REPO}" --private --source=. --remote=origin --push

echo "Done. Repo: https://github.com/${ORG}/${REPO}"
echo "Tip: mentees normally create their own repo from the template; add yourself as collaborator only if they want on-PR reviews."
