import pytest
from django.urls import reverse

pytestmark = pytest.mark.api


def test_health_url_path():
    assert reverse("health-check") == "/api/health/"


def test_health_check_returns_ok(client):
    response = client.get(reverse("health-check"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_check_rejects_post(client):
    response = client.post(reverse("health-check"))

    assert response.status_code == 405
