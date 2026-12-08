import time
from unittest.mock import Mock

import jwt
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from tutberry.jwt_auth import issue_access_token


@pytest.mark.django_db
def test_jwt_access_validation(settings):
    settings.JWT_SIGNING_KEY = "test-only-signing-key-not-for-deployment"
    user = get_user_model().objects.create_user(username="jwt-user", password="test-password")
    client = APIClient()
    valid = issue_access_token(user)
    assert client.post("/api/bookings", {}, format="json", HTTP_AUTHORIZATION=f"Bearer {valid}").status_code == 400
    claims = jwt.decode(valid, settings.JWT_SIGNING_KEY, algorithms=["HS256"], audience="tutberry-api")
    for patch in ({"exp": int(time.time()) - 1}, {"typ": "refresh"}, {"aud": "other"}, {"exp": claims["iat"] + 3600}):
        bad = jwt.encode({**claims, **patch}, settings.JWT_SIGNING_KEY, algorithm="HS256")
        assert client.post("/api/bookings", {}, format="json", HTTP_AUTHORIZATION=f"Bearer {bad}").status_code == 401
    for algorithm, key in (("HS384", settings.JWT_SIGNING_KEY), ("HS256", "different-test-key-not-for-deployment")):
        bad = jwt.encode(claims, key, algorithm=algorithm)
        assert client.post("/api/bookings", {}, format="json", HTTP_AUTHORIZATION=f"Bearer {bad}").status_code == 401


@pytest.mark.django_db
def test_token_issuance_and_rate_limit(settings, monkeypatch):
    settings.JWT_SIGNING_KEY = "test-only-signing-key-not-for-deployment"
    get_user_model().objects.create_user(username="jwt-issuer", password="test-password")
    cache = Mock()
    cache.eval.return_value = 1
    monkeypatch.setattr("tutberry.token_api.client_for", lambda url: cache)
    client = APIClient()
    response = client.post("/api/token", {"username": "jwt-issuer", "password": "test-password"}, format="json")
    assert response.status_code == 200
    assert response.json()["expires_in"] == 900
    assert "no-store" in response["Cache-Control"]
    assert client.post("/api/token", {"username": "jwt-issuer", "password": "wrong"}, format="json").status_code == 401
    cache.eval.return_value = 61
    assert client.post("/api/token", {}, format="json").status_code == 429
