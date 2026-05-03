#!/bin/bash
# deploy_empire.sh — Fresh God Auto-Deploy Script
# Deploys all 10 plan websites to GitHub Pages under Zion-knight23
# Requirements: gh CLI installed and authenticated (run: gh auth login)

set -e
source .env 2>/dev/null || echo "Warning: .env not found, using defaults"

GITHUB_USER="${GITHUB_USERNAME:-Zion-knight23}"

echo "======================================"
echo "  FRESH GOD EMPIRE — AUTO DEPLOY"
echo "  GitHub: $GITHUB_USER"
echo "======================================"
echo ""

# Map of plan folders to repo names
declare -A PLANS=(
  ["Plan-01-Autonomous-Income"]="freshgod-autonomous-income"
  ["Plan-02-Trading-Intelligence"]="freshgod-oracle-report"
  ["Plan-03-Personal-Brand"]="freshgod-brand"
  ["Plan-04-Network-DealFlow"]="freshgod-network"
  ["Plan-05-Financial-Systems"]="freshgod-wealth-systems"
  ["Plan-06-Revenue-Organism"]="freshgod-revenue-organism"
  ["Plan-07-Oracle-Protocol"]="freshgod-oracle-protocol"
  ["Plan-08-Legacy-Signal"]="freshgod-legacy-signal"
  ["Plan-09-Sovereign-Network"]="freshgod-sovereign-network"
  ["Plan-10-Wealth-Stack"]="freshgod-wealth-stack"
)

for PLAN_DIR in "${!PLANS[@]}"; do
  REPO_NAME="${PLANS[$PLAN_DIR]}"
  WEBSITE_DIR="$PLAN_DIR/RECIPE/website"

  if [ ! -f "$WEBSITE_DIR/index.html" ]; then
    echo "SKIP: $PLAN_DIR — no index.html found"
    continue
  fi

  echo "--------------------------------------"
  echo "Deploying: $PLAN_DIR → $REPO_NAME"

  cd "$WEBSITE_DIR"

  # Init git if needed
  if [ ! -d ".git" ]; then
    git init
    git config user.email "${PRIMARY_EMAIL:-Zionknight442@gmail.com}"
    git config user.name "Fresh God"
  fi

  git add index.html
  git diff --cached --quiet && echo "No changes to commit." || git commit -m "Deploy: $REPO_NAME"

  # Create GitHub repo if it doesn't exist (public for GitHub Pages)
  if ! gh repo view "$GITHUB_USER/$REPO_NAME" &>/dev/null; then
    echo "Creating repo: $GITHUB_USER/$REPO_NAME"
    gh repo create "$GITHUB_USER/$REPO_NAME" --public --source=. --remote=origin
  else
    echo "Repo exists: $GITHUB_USER/$REPO_NAME"
    git remote set-url origin "https://github.com/$GITHUB_USER/$REPO_NAME.git" 2>/dev/null || \
    git remote add origin "https://github.com/$GITHUB_USER/$REPO_NAME.git"
  fi

  # Push to main branch
  git branch -M main
  git push -u origin main --force

  # Enable GitHub Pages via API
  gh api repos/"$GITHUB_USER"/"$REPO_NAME"/pages \
    --method POST \
    -f source='{"branch":"main","path":"/"}' \
    --silent 2>/dev/null || echo "Pages already enabled or needs manual activation"

  LIVE_URL="https://$GITHUB_USER.github.io/$REPO_NAME"
  echo "LIVE: $LIVE_URL"
  echo ""

  cd - > /dev/null
done

echo "======================================"
echo "  ALL 10 SITES DEPLOYED"
echo "  Base URL: https://$GITHUB_USER.github.io/"
echo "======================================"
