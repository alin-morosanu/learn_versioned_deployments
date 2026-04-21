import pytest
from django.test import override_settings

from features.models import FeatureFlag


@pytest.fixture
def search_flag(db):
    flag, _ = FeatureFlag.objects.update_or_create(
        name="advanced_search",
        defaults={
            "enabled": False,
            "strategy": FeatureFlag.RolloutStrategy.BOOLEAN,
            "min_version": "",
        },
    )
    return flag


@pytest.mark.django_db
class TestProductList:
    def test_product_list_always_accessible(self, client):
        response = client.get("/products/")
        assert response.status_code == 200

    def test_search_link_hidden_when_flag_off(self, client, search_flag):
        response = client.get("/products/")
        assert b"Advanced Search" not in response.content

    def test_search_link_shown_when_flag_on(self, client, search_flag):
        search_flag.enabled = True
        search_flag.save()
        response = client.get("/products/")
        assert b"Advanced Search" in response.content


@pytest.mark.django_db
class TestFeatureFlaggedView:
    def test_search_returns_404_when_flag_off(self, client, search_flag):
        response = client.get("/products/search/")
        assert response.status_code == 404

    def test_search_accessible_when_flag_on(self, client, search_flag):
        search_flag.enabled = True
        search_flag.save()
        response = client.get("/products/search/")
        assert response.status_code == 200

    @override_settings(APP_VERSION="1.0.0")
    def test_version_gated_flag_blocks_old_version(self, client, db):
        FeatureFlag.objects.update_or_create(
            name="advanced_search",
            defaults={
                "enabled": True,
                "strategy": FeatureFlag.RolloutStrategy.BOOLEAN,
                "min_version": "2.0.0",
            },
        )
        response = client.get("/products/search/")
        assert response.status_code == 404

    @override_settings(APP_VERSION="2.0.0")
    def test_version_gated_flag_allows_new_version(self, client, db):
        FeatureFlag.objects.update_or_create(
            name="advanced_search",
            defaults={
                "enabled": True,
                "strategy": FeatureFlag.RolloutStrategy.BOOLEAN,
                "min_version": "2.0.0",
            },
        )
        response = client.get("/products/search/")
        assert response.status_code == 200
