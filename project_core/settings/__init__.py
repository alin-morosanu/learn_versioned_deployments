import os

environment = os.environ.get("DJANGO_ENV", "development")

match environment:
    case "production":
        from .production import *  # noqa: F401, F403
    case _:
        from .development import *  # noqa: F401, F403
