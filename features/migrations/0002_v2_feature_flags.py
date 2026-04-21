"""
Feature flag migration for v2.0.0 deployment.

This data migration creates the feature flags that ship with v2.0.0.
Each versioned release can have its own migration that defines which
flags are introduced in that version.

Run order:
  1. Code deploys with the new migration
  2. `python manage.py migrate` creates the flags
  3. Flags start disabled (enabled=False) — safe by default
  4. Ops team enables them via admin or CLI when ready

This is the recommended pattern for production feature flags:
  - Ship the code + flag definition together
  - Activate the flag separately after verifying the deploy is stable
"""

from django.db import migrations


def create_v2_flags(apps, schema_editor):
    FeatureFlag = apps.get_model("features", "FeatureFlag")

    flags = [
        {
            "name": "advanced_search",
            "description": "Advanced product search with filters. Ships in v2.0.0.",
            "enabled": False,
            "strategy": "boolean",
            "min_version": "2.0.0",
        },
        {
            "name": "dark_mode",
            "description": "Dark mode UI theme. Ships in v2.0.0, rolled out gradually.",
            "enabled": False,
            "strategy": "percentage",
            "min_version": "2.0.0",
            "rollout_percentage": 10,
        },
    ]

    for flag_data in flags:
        FeatureFlag.objects.get_or_create(name=flag_data["name"], defaults=flag_data)


def remove_v2_flags(apps, schema_editor):
    FeatureFlag = apps.get_model("features", "FeatureFlag")
    FeatureFlag.objects.filter(name__in=["advanced_search", "dark_mode"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("features", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_v2_flags, remove_v2_flags),
    ]
