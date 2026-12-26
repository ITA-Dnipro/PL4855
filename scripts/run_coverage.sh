#!/usr/bin/env bash
# Run the backend test suite with coverage.
# Usage: scripts/run_coverage.sh [extra pytest args]
# Reports: terminal summary, coverage.xml (Codecov) and htmlcov/index.html.
set -euo pipefail

cd "$(dirname "$0")/.."
export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-local-test-secret-key}"

python -m pytest \
    --cov \
    --cov-report=term-missing \
    --cov-report=xml \
    --cov-report=html \
    "$@"
