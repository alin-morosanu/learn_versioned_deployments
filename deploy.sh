#!/usr/bin/env bash
# deploy.sh — Versioned deployment script
#
# Usage:
#   ./deploy.sh <version>
#   ./deploy.sh 2.0.0
#
# This script demonstrates a versioned deployment workflow:
# 1. Validates the version matches the git tag
# 2. Verifies pyproject.toml version matches
# 3. Runs migrations
# 4. Collects static files
# 5. Lists feature flag status

set -euo pipefail

VERSION="${1:?Usage: ./deploy.sh <version>}"

echo "=== Deploying version ${VERSION} ==="

# Step 1: Verify git tag exists
echo "[1/5] Verifying git tag v${VERSION}..."
if ! git rev-parse "v${VERSION}" >/dev/null 2>&1; then
    echo "ERROR: Git tag v${VERSION} not found."
    echo "Create it with: git tag v${VERSION} && git push origin v${VERSION}"
    exit 1
fi
git checkout "v${VERSION}"

# Step 2: Verify pyproject.toml version matches
echo "[2/5] Verifying pyproject.toml version..."
TOML_VERSION=$(python -c "
import tomllib
with open('pyproject.toml', 'rb') as f:
    print(tomllib.load(f)['project']['version'])
")
if [ "${TOML_VERSION}" != "${VERSION}" ]; then
    echo "ERROR: pyproject.toml version (${TOML_VERSION}) does not match ${VERSION}"
    exit 1
fi
echo "  pyproject.toml version: ${TOML_VERSION} ✓"

# Step 3: Run migrations
echo "[3/5] Running database migrations..."
python manage.py migrate --no-input

# Step 4: Collect static files (production only)
if [ "${DJANGO_ENV:-development}" = "production" ]; then
    echo "[4/5] Collecting static files..."
    python manage.py collectstatic --no-input
else
    echo "[4/5] Skipping collectstatic (not production)"
fi

# Step 5: List feature flags to see what's active at this version
echo "[5/5] Feature flags status after deploy:"
python manage.py list_flags || true

echo ""
echo "Deployment of v${VERSION} complete!"
echo ""
echo "To manage feature flags:"
echo "  python manage.py create_flag <name> --enabled --min-version ${VERSION}"
echo "  python manage.py toggle_flag <name> on|off"
echo "  python manage.py list_flags"
