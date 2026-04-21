from django.contrib import admin

from .models import FeatureFlag


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "enabled",
        "strategy",
        "min_version",
        "rollout_percentage",
        "updated_at",
    ]
    list_filter = ["enabled", "strategy"]
    search_fields = ["name", "description"]
    list_editable = ["enabled"]
    filter_horizontal = ["allowed_users"]
    fieldsets = [
        (None, {"fields": ["name", "description", "enabled"]}),
        ("Rollout Strategy", {"fields": ["strategy", "rollout_percentage"]}),
        ("Version Gating", {"fields": ["min_version"]}),
        ("Time Boxing", {"fields": ["start_date", "end_date"]}),
        ("User Targeting", {"fields": ["allowed_users"]}),
    ]
