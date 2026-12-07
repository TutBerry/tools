import base64

import pytest
from django.contrib.auth import get_user_model
from django.test import Client


def test_oversized_json_rejected():
    response = Client().post("/api/bookings", data=b"x" * (1024 * 1024 + 1), content_type="application/json")
    assert response.status_code == 413


def test_security_headers():
    response = Client().get("/health")
    assert response.status_code == 200
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"


@pytest.mark.django_db
def test_invalid_credentials_do_not_disclose_account_existence():
    get_user_model().objects.create_user(username="security-test-user", password="unused-test-password")
    client = Client()
    responses = []
    for username in ("security-test-user", "missing-security-test-user"):
        credentials = base64.b64encode(f"{username}:incorrect".encode()).decode()
        response = client.post(
            "/api/bookings", data="{}", content_type="application/json",
            HTTP_AUTHORIZATION=f"Basic {credentials}",
        )
        assert response.status_code == 401
        assert response["WWW-Authenticate"].startswith("Basic")
        assert "no-store" in response["Cache-Control"]
        responses.append(response.json())
    assert responses[0] == responses[1]


def test_anonymous_booking_is_denied():
    response = Client().post("/api/bookings", data="{}", content_type="application/json")
    assert response.status_code == 401
    assert response.json()["status"] == 401


def test_public_probes_remain_accessible():
    client = Client()
    for path in ("/health", "/version"):
        assert client.get(path).status_code == 200


def test_internal_error_does_not_expose_exception_details(monkeypatch, settings):
    settings.DEBUG = False

    def fail(*args, **kwargs):
        raise RuntimeError("internal-diagnostic-marker")

    monkeypatch.setattr("tutberry.api_search.cached_search", fail)
    response = Client(raise_request_exception=False).get(
        "/api/listings", {"start_date": "2030-01-01", "end_date": "2030-01-02"}
    )
    assert response.status_code == 500
    assert b"internal-diagnostic-marker" not in response.content
    assert b"Traceback" not in response.content
    assert "no-store" in response["Cache-Control"]
