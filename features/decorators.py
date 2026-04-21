import functools

from django.http import HttpResponseNotFound

from features.models import FeatureFlag


def require_feature(flag_name: str):
    """
    View decorator that returns 404 if the feature flag is not enabled.

    Usage:
        @require_feature("new_checkout")
        def checkout_v2(request):
            ...
    """

    def decorator(view_func):
        @functools.wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = getattr(request, "user", None)
            if not FeatureFlag.objects.is_enabled(flag_name, user):
                return HttpResponseNotFound("Feature not available.")
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
