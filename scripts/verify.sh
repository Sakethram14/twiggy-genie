#!/usr/bin/env bash
# Every offline check in one go. Needs Python 3.11+, Node 22+ and an empty PostgreSQL database:
#   TEST_DATABASE_URL=postgresql://twiggy:twiggy@localhost:5432/twiggy_test ./scripts/verify.sh
# The test database is WIPED. Do not point it at anything you want to keep.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${TEST_DATABASE_URL:?Set TEST_DATABASE_URL to an empty scratch database}"

step() { printf '\n== %s\n' "$1"; }

step "Python format and lint"
(cd backend && ruff format --check app tests ../evals ../scripts ../server.py && ruff check app tests ../evals ../scripts ../server.py)
step "Python types"
(cd backend && mypy)
step "Tests: rules, dataset, accounts, commerce, checkout, MCP, agent"
(cd backend && python -m pytest -q)
step "Migrations match the models"
(cd backend && DATABASE_URL="$TEST_DATABASE_URL" alembic check)
step "Frontend lint, types and build"
(cd frontend && npm ci --silent && npm run lint --silent && npm run build --silent)
step "No secrets in the tree"
if grep -rInE '(sk-[A-Za-z0-9]{20}|AIza[0-9A-Za-z_-]{30}|gsk_[A-Za-z0-9]{20}|twg_[A-Za-z0-9_-]{30}|npg_[A-Za-z0-9]{10})' . \
  --exclude-dir={node_modules,.git,dist,.venv,venv}; then
  echo "Possible secret found above." && exit 1
fi
printf '\nAll checks passed.\n'
