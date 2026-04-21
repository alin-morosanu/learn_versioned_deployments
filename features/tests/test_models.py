from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.test import override_settings
from django.utils import timezone

from features.models import FeatureFlag


@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", password="testpass123")


@pytest.fixture
def another_user(db):
    return User.objects.create_user(username="otheruser", password="testpass123")


@pytest.fixture
def boolean_flag(db):
    return FeatureFlag.objects.create(
        name="test_boolean",
        enabled=True,
        strategy=FeatureFlag.RolloutStrategy.BOOLEAN,
    )


@pytest.fixture
def disabled_flag(db):
    return FeatureFlag.objects.create(
        name="test_disabled",
        enabled=False,
        strategy=FeatureFlag.RolloutStrategy.BOOLEAN,
    )


@pytest.fixture
def version_gated_flag(db):
    return FeatureFlag.objects.create(
        name="test_versioned",
        enabled=True,
        strategy=FeatureFlag.RolloutStrategy.BOOLEAN,
        min_version="2.0.0",
    )


@pytest.fixture
def percentage_flag(db):
    return FeatureFlag.objects.create(
        name="test_percentage",
        enabled=True,
        strategy=FeatureFlag.RolloutStrategy.PERCENTAGE,
        rollout_percentage=50,
    )


@pytest.fixture
def user_list_flag(db, user):
    flag = FeatureFlag.objects.create(
        name="test_user_list",
        enabled=True,
        strategy=FeatureFlag.RolloutStrategy.USER_LIST,
    )
    flag.allowed_users.add(user)
    return flag


# --- Boolean strategy tests ---


class TestBooleanFlag:
    def test_enabled_flag_returns_true(self, boolean_flag):
        assert boolean_flag.is_enabled_for() is True

    def test_disabled_flag_returns_false(self, disabled_flag):
        assert disabled_flag.is_enabled_for() is False

    def test_manager_is_enabled(self, boolean_flag):
        assert FeatureFlag.objects.is_enabled("test_boolean") is True

    def test_manager_nonexistent_flag_returns_default(self, db):
        assert FeatureFlag.objects.is_enabled("nonexistent") is False


# --- Version gating tests ---


class TestVersionGating:
    @override_settings(APP_VERSION="1.0.0")
    def test_below_min_version_returns_false(self, version_gated_flag):
        assert version_gated_flag.is_enabled_for() is False

    @override_settings(APP_VERSION="2.0.0")
    def test_exact_min_version_returns_true(self, version_gated_flag):
        assert version_gated_flag.is_enabled_for() is True

    @override_settings(APP_VERSION="3.0.0")
    def test_above_min_version_returns_true(self, version_gated_flag):
        assert version_gated_flag.is_enabled_for() is True

    def test_parse_version(self):
        assert FeatureFlag._parse_version("2.1.0") == (2, 1, 0)
        assert FeatureFlag._parse_version("invalid") == (0, 0, 0)


# --- Percentage rollout tests ---


class TestPercentageRollout:
    def test_anonymous_user_excluded(self, percentage_flag):
        assert percentage_flag.is_enabled_for(None) is False

    def test_deterministic_for_same_user(self, percentage_flag, user):
        # Should always return the same result for the same user+flag
        results = [percentage_flag.is_enabled_for(user) for _ in range(10)]
        assert len(set(results)) == 1  # All same

    def test_zero_percent_excludes_all(self, db, user):
        flag = FeatureFlag.objects.create(
            name="zero_pct",
            enabled=True,
            strategy=FeatureFlag.RolloutStrategy.PERCENTAGE,
            rollout_percentage=0,
        )
        assert flag.is_enabled_for(user) is False

    def test_hundred_percent_includes_all(self, db, user):
        flag = FeatureFlag.objects.create(
            name="full_pct",
            enabled=True,
            strategy=FeatureFlag.RolloutStrategy.PERCENTAGE,
            rollout_percentage=100,
        )
        assert flag.is_enabled_for(user) is True


# --- User list tests ---


class TestUserListStrategy:
    def test_allowed_user_gets_access(self, user_list_flag, user):
        assert user_list_flag.is_enabled_for(user) is True

    def test_non_allowed_user_denied(self, user_list_flag, another_user):
        assert user_list_flag.is_enabled_for(another_user) is False

    def test_anonymous_user_denied(self, user_list_flag):
        assert user_list_flag.is_enabled_for(None) is False


# --- Date range tests ---


class TestDateRange:
    def test_future_start_date_returns_false(self, db):
        flag = FeatureFlag.objects.create(
            name="future_flag",
            enabled=True,
            start_date=timezone.now() + timedelta(days=7),
        )
        assert flag.is_enabled_for() is False

    def test_past_end_date_returns_false(self, db):
        flag = FeatureFlag.objects.create(
            name="expired_flag",
            enabled=True,
            end_date=timezone.now() - timedelta(days=1),
        )
        assert flag.is_enabled_for() is False

    def test_within_date_range_returns_true(self, db):
        flag = FeatureFlag.objects.create(
            name="active_flag",
            enabled=True,
            start_date=timezone.now() - timedelta(days=1),
            end_date=timezone.now() + timedelta(days=7),
        )
        assert flag.is_enabled_for() is True
