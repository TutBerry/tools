from unittest.mock import Mock

import pytest
from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APIClient

from tutberry.jwt_auth import issue_access_token, issue_refresh_token


@pytest.mark.django_db
@override_settings(JWT_SIGNING_KEY="test-signing-key-with-at-least-32-bytes")
def test_refresh_and_access_are_not_interchangeable(monkeypatch):
    cache = Mock()
    cache.eval.return_value = 1
    monkeypatch.setattr("tutberry.token_api.client_for", lambda url: cache)
    user = User.objects.create_user(username="refresh-user", password="test-password")
    client = APIClient()
    token = issue_refresh_token(user)
    response = client.post("/api/token/refresh", {"refresh_token": token}, format="json")
    assert response.status_code == 200
    assert response.json()["refresh_token"]
    assert client.post("/api/token/refresh", {"refresh_token": issue_access_token(user)}, format="json").status_code == 401
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert client.post("/api/bookings", {}, format="json").status_code == 401
    user.is_active = False
    user.save()
    assert client.post("/api/token/refresh", {"refresh_token": token}, format="json").status_code == 401
