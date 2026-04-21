from features.models import FeatureFlag


class FeatureFlagMiddleware:
    """
    Middleware that loads active feature flags into request.feature_flags.

    This avoids repeated DB queries in views/templates by pre-loading
    the flags once per request.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        flags = FeatureFlag.objects.filter(enabled=True)
        request.feature_flags = {
            flag.name: flag.is_enabled_for(getattr(request, "user", None))
            for flag in flags
        }
        response = self.get_response(request)
        return response
