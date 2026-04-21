from django import template

from features.models import FeatureFlag

register = template.Library()


@register.simple_tag(takes_context=True)
def feature_enabled(context, flag_name: str) -> bool:
    """
    Template tag to check if a feature flag is enabled.

    Usage in templates:
        {% load feature_flags %}

        {% feature_enabled "dark_mode" as has_dark_mode %}
        {% if has_dark_mode %}
            ... dark mode UI ...
        {% endif %}
    """
    request = context.get("request")
    if request and hasattr(request, "feature_flags"):
        return request.feature_flags.get(flag_name, False)

    # Fallback: query directly
    user = getattr(request, "user", None) if request else None
    return FeatureFlag.objects.is_enabled(flag_name, user)
