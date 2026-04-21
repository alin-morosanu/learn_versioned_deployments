# Versioned Django Deployments with Feature Flags

A learning project that demonstrates how to deploy Django applications with **version-gated feature flags** — shipping new features to production safely behind toggles that can be activated independently of code deployment.

## What You'll Learn

1. **Split Django settings** — environment-specific configuration (`development.py` / `production.py`)
2. **Feature flag model** — database-backed flags with multiple rollout strategies
3. **Version gating** — features that only activate when `APP_VERSION` meets a minimum
4. **Gradual rollout** — percentage-based rollout to a subset of users
5. **User targeting** — flags enabled only for specific allow-listed users
6. **Time-boxed features** — flags with start/end dates
7. **View protection** — `@require_feature` decorator that returns 404 when flag is off
8. **Template integration** — `{% feature_enabled %}` template tag to show/hide UI
9. **Middleware** — pre-loads flags once per request to avoid repeated DB queries
10. **Data migrations** — ship flag definitions alongside the code in versioned migrations

## Quick Start

```bash
# Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install django pytest pytest-django

# Run migrations (creates DB + feature flags)
python manage.py migrate

# Seed sample products
python manage.py seed_products

# Start the dev server
python manage.py runserver
```

Visit http://127.0.0.1:8000/products/ — you'll see the product list but no "Advanced Search" link (the flag is off).

## Try It Out

### 1. See the flags

```bash
python manage.py list_flags
```

Both `advanced_search` and `dark_mode` are **OFF** by default (safe deployment).

### 2. Enable a feature flag

```bash
python manage.py toggle_flag advanced_search on
```

Refresh http://127.0.0.1:8000/products/ — the "Advanced Search" link now appears, and `/products/search/` is accessible.

### 3. Turn it back off

```bash
python manage.py toggle_flag advanced_search off
```

The search page instantly returns 404 again. No redeploy needed.

### 4. Create a new flag

```bash
python manage.py create_flag new_checkout --description "Redesigned checkout flow" --min-version 3.0.0
```

This flag won't activate until the version in `pyproject.toml` is bumped to `3.0.0` — even if you set `enabled=True`.

### 5. Simulate a versioned deployment

```bash
# Deploy version 2.0.0 — version-gated flags become eligible
bash deploy.sh 2.0.0
```

## Project Structure

```
pyproject.toml               # Single source of truth for app version
deploy.sh                    # Versioned deployment script

project_core/
  settings/
    __init__.py          # Auto-detects DJANGO_ENV (development/production)
    base.py              # Shared settings, reads APP_VERSION from pyproject.toml
    development.py       # DEBUG=True, SQLite
    production.py        # DEBUG=False, PostgreSQL, security headers
  urls.py

features/                # Feature flag app (reusable in your projects)
  models.py              # FeatureFlag model + manager
  admin.py               # Admin UI for managing flags
  middleware.py           # Loads flags into request.feature_flags
  decorators.py           # @require_feature view decorator
  templatetags/
    feature_flags.py      # {% feature_enabled "name" as var %} template tag
  management/commands/
    create_flag.py        # python manage.py create_flag <name>
    toggle_flag.py        # python manage.py toggle_flag <name> on|off
    list_flags.py         # python manage.py list_flags
  migrations/
    0001_initial.py       # Schema migration
    0002_v2_feature_flags.py  # Data migration — ships flags with v2.0.0
  tests/
    test_models.py        # 17 tests for all flag strategies

products/                 # Demo app showing flags in action
  models.py               # Simple Product model
  views.py                # product_list (always on) + product_search (flagged)
  urls.py
  tests/
    test_views.py          # 8 integration tests

templates/
  base.html               # Shows/hides nav links based on flags
  products/
    list.html              # Product listing with conditional flag UI
    search.html            # Advanced search (behind feature flag)

deploy.sh                 # Versioned deployment script
```

## How Feature Flags Work

### The FeatureFlag Model

Each flag supports multiple gating strategies:

| Strategy | How it works |
|----------|-------------|
| **Boolean** | Simple on/off toggle |
| **Percentage** | Enabled for N% of users (deterministic by user ID) |
| **User List** | Enabled only for specific allow-listed users |

Plus cross-cutting gates that apply to all strategies:

| Gate | Purpose |
|------|---------|
| **min_version** | Flag only activates when `APP_VERSION >= min_version` |
| **start_date / end_date** | Time-boxed availability |

### In Views — `@require_feature` Decorator

```python
from features.decorators import require_feature

@require_feature("advanced_search")
def product_search(request):
    # Returns 404 if flag is off
    ...
```

### In Templates — `{% feature_enabled %}` Tag

```html
{% load feature_flags %}

{% feature_enabled "dark_mode" as has_dark_mode %}
{% if has_dark_mode %}
    <link rel="stylesheet" href="dark-theme.css">
{% endif %}
```

### In Python Code — Manager Method

```python
from features.models import FeatureFlag

if FeatureFlag.objects.is_enabled("new_checkout", request.user):
    # new checkout logic
else:
    # old checkout logic
```

## Versioned Deployment Workflow

The key insight: **deploy code and flag definitions together, but activate flags separately**.

### Where the Version Lives

The **single source of truth** for the app version is `pyproject.toml`:

```toml
[project]
version = "2.0.0"
```

Django reads it at startup using `tomllib` (Python 3.11+ stdlib) in `project_core/settings/base.py`:

```python
import tomllib

with open(BASE_DIR / "pyproject.toml", "rb") as f:
    APP_VERSION = tomllib.load(f)["project"]["version"]
```

This is read once when Django starts. Feature flags compare their `min_version` against this value.

**Why `pyproject.toml` + `tomllib`?**

| Approach | Requires install? | Tracked in git? | Best for |
|----------|-------------------|-----------------|----------|
| **`pyproject.toml` + `tomllib`** ✓ | No | Yes | Django projects run in place |
| `importlib.metadata` | Only if you choose that approach (editable/package install) | Yes | Distributable Python packages |
| Environment variable | No | No | CI/CD-managed deployments |
| Hardcoded in settings | No | Yes | Quick prototypes |

Since this Django project is **not a pip-distributable package**, this repo uses `pyproject.toml` + `tomllib` and does **not** require `pip install -e .`.

### Release Workflow

```
1. Bump version in pyproject.toml    →  version = "2.0.0"
2. Commit and tag                    →  git tag v2.0.0
3. Deploy                            →  bash deploy.sh 2.0.0
   ├── Validates git tag v2.0.0 exists
   ├── Verifies pyproject.toml matches
   ├── Runs migrations (creates new flags, disabled by default)
   └── Lists flag status
4. Activate features when stable     →  python manage.py toggle_flag advanced_search on
5. Roll back instantly if needed     →  python manage.py toggle_flag advanced_search off
```

### Version Gating in Action

```
v1.0.0 (pyproject.toml: version = "1.0.0")
  └── App runs with no feature flags
      Flags with min_version="2.0.0" cannot activate, even if enabled=True

v2.0.0 (pyproject.toml: version = "2.0.0")
  ├── Migration 0002 creates "advanced_search" and "dark_mode" flags (disabled)
  ├── Code includes new search view behind @require_feature
  ├── Templates conditionally show UI based on flags
  └── Flags are OFF — users see no change

v2.0.0 (activate features)
  ├── Ops verifies deploy is stable
  ├── `toggle_flag advanced_search on` — instant activation
  ├── `toggle_flag dark_mode on` — rolls out to 10% of users
  └── If issues found: `toggle_flag advanced_search off` — instant rollback
```

## Running Tests

```bash
python -m pytest -v
```

25 tests covering:
- Boolean, percentage, user-list strategies
- Version gating (below/at/above min version)
- Date range checks
- View decorator behavior (404 when off, 200 when on)
- Template tag conditional rendering

## Public Repo Safety Checklist

Before pushing this repo publicly:

1. Use environment variables for secrets in non-local environments:
  - `DJANGO_SECRET_KEY`
  - `DB_PASSWORD`
2. Do not commit local state files (`.env`, `db.sqlite3`, `.venv`) — these are already ignored.
3. Secret scanning is enabled in CI via GitHub Actions workflow at `.github/workflows/secret-scan.yml`.
4. If a real secret was ever committed or used previously, rotate it before publishing.

## First Public Push (Safe Flow)

Use this sequence for your first public GitHub push:

```bash
# 1) Confirm tests and checks pass
source .venv/bin/activate
python manage.py check
python -m pytest -q

# 2) Review exactly what you are about to publish
git status
git diff

# 3) Commit local changes
git add .
git commit -m "chore: prepare public release with security hardening"

# 4) Create an empty public repo on GitHub, then add remote
git remote add origin https://github.com/<your-username>/<your-repo>.git

# 5) Push main branch
git push -u origin main
```

After the first push, tag your release version:

```bash
git tag v2.0.0
git push origin v2.0.0
```

Recommended GitHub repository settings:

1. Enable branch protection for `main`:
  - Require pull requests before merge
  - Require status checks to pass (`Secret Scan`)
2. Enable GitHub Secret Scanning and Push Protection (Security tab).
3. Keep Actions enabled for this repository.
4. Require signed-in reviewers for changes to deployment and settings files.

## Admin Interface

Create a superuser and manage flags from the Django admin:

```bash
python manage.py createsuperuser
python manage.py runserver
# Visit http://127.0.0.1:8000/admin/features/featureflag/
```
