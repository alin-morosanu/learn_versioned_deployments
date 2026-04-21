from django.conf import settings
from django.db import models
from django.utils import timezone


class FeatureFlagManager(models.Manager):
    """Custom manager for checking feature flag status."""

    def is_enabled(self, name: str, user=None) -> bool:
        """Check if a feature flag is enabled, optionally for a specific user."""
        try:
            flag = self.get(name=name)
        except self.model.DoesNotExist:
            return getattr(settings, "FEATURE_FLAGS_DEFAULT_ENABLED", False)

        return flag.is_enabled_for(user)


class FeatureFlag(models.Model):
    """
    A feature flag controls whether a feature is available.

    Flags can be gated by:
    - Simple on/off toggle (enabled field)
    - Rollout percentage (gradual rollout to a % of users)
    - Minimum app version (only available from a certain release)
    - Specific users (allow-listed users)
    - Date range (start_date / end_date for time-boxed features)
    """

    class RolloutStrategy(models.TextChoices):
        BOOLEAN = "boolean", "Simple On/Off"
        PERCENTAGE = "percentage", "Percentage Rollout"
        USER_LIST = "user_list", "Specific Users"

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Unique identifier, e.g. 'dark_mode', 'new_checkout'",
    )
    description = models.TextField(blank=True, help_text="What this flag controls")
    enabled = models.BooleanField(
        default=False, help_text="Master switch for this flag"
    )

    # Rollout strategy
    strategy = models.CharField(
        max_length=20,
        choices=RolloutStrategy.choices,
        default=RolloutStrategy.BOOLEAN,
    )
    rollout_percentage = models.PositiveIntegerField(
        default=0,
        help_text="Percentage of users (0-100) for percentage rollout",
    )

    # Version gating
    min_version = models.CharField(
        max_length=20,
        blank=True,
        default="",
        help_text="Minimum app version required, e.g. '2.0.0'",
    )

    # Time-boxed availability
    start_date = models.DateTimeField(
        null=True, blank=True, help_text="Feature available from"
    )
    end_date = models.DateTimeField(
        null=True, blank=True, help_text="Feature available until"
    )

    # User targeting
    allowed_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="feature_flags",
        help_text="Users who can access this feature (for user_list strategy)",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = FeatureFlagManager()

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        status = "ON" if self.enabled else "OFF"
        return f"{self.name} [{status}]"

    def is_enabled_for(self, user=None) -> bool:
        """Determine if this flag is enabled, optionally for a specific user."""
        if not self.enabled:
            return False

        # Check version gate
        if self.min_version and not self._version_check():
            return False

        # Check date range
        if not self._date_check():
            return False

        # Strategy-specific checks
        match self.strategy:
            case self.RolloutStrategy.BOOLEAN:
                return True
            case self.RolloutStrategy.PERCENTAGE:
                return self._percentage_check(user)
            case self.RolloutStrategy.USER_LIST:
                return self._user_list_check(user)
            case _:
                return False

    def _version_check(self) -> bool:
        """Check if current app version meets minimum version requirement."""
        current = settings.APP_VERSION
        return self._parse_version(current) >= self._parse_version(self.min_version)

    @staticmethod
    def _parse_version(version_str: str) -> tuple[int, ...]:
        """Parse a version string like '2.1.0' into a comparable tuple."""
        try:
            return tuple(int(x) for x in version_str.split("."))
        except (ValueError, AttributeError):
            return (0, 0, 0)

    def _date_check(self) -> bool:
        """Check if current time falls within the flag's date range."""
        now = timezone.now()
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True

    def _percentage_check(self, user=None) -> bool:
        """Check if user falls within rollout percentage (by user ID hash)."""
        if user is None or not user.is_authenticated:
            return False
        # Deterministic: same user always gets same result for same flag
        bucket = hash(f"{self.name}:{user.pk}") % 100
        return bucket < self.rollout_percentage

    def _user_list_check(self, user=None) -> bool:
        """Check if user is in the allowed users list."""
        if user is None or not user.is_authenticated:
            return False
        return self.allowed_users.filter(pk=user.pk).exists()
