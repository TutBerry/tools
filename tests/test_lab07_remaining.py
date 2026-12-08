import uuid
from unittest.mock import Mock

import pytest
from django.contrib.auth.models import User
from django.test import Client
from rest_framework.test import APIClient

from tutberry.models import AuditRecord, BookingRecord, ListingRecord, OutboxRecord


def test_health_does_not_call_dependency_probes(monkeypatch):
    for name in ("database_probe", "cache_probe", "broker_probe"):
        monkeypatch.setattr(f"tutberry.readiness.{name}", Mock(side_effect=RuntimeError))
    assert Client().get("/health").status_code == 200


def test_search_limit_headers_and_source(monkeypatch):
    limiter = Mock(return_value=(False, 0, 1))
    monkeypatch.setattr("tutberry.api_search.allow_search", limiter)
    response = Client().get("/api/listings", REMOTE_ADDR="192.0.2.1")
    assert response.status_code == 429
    assert response["RateLimit-Limit"] == "1800"
    assert response["Retry-After"] == "1"
    limiter.assert_called_once_with("ip:192.0.2.1")


@pytest.mark.django_db
def test_booking_audit_correlation_and_transaction_rollback(monkeypatch):
    user = User.objects.create_user(username="audit-transaction-user", password="test-password")
    listing = ListingRecord.objects.create(owner_id=uuid.uuid4(), title="Drill", daily_rate=100, deposit=20, status="active")
    client = APIClient()
    client.force_authenticate(user=user)
    payload = {"listing_id": str(listing.id), "start_date": "2038-01-01", "end_date": "2038-01-02"}
    response = client.post("/api/bookings", payload, format="json", HTTP_X_REQUEST_ID="audit-test-1")
    assert response.status_code == 201
    assert AuditRecord.objects.get(object_id=response.json()["id"]).request_id == response["X-Request-Id"]
    monkeypatch.setattr("tutberry.api_booking.AuditRecord.objects.create", Mock(side_effect=RuntimeError("audit failure")))
    payload.update(start_date="2038-02-01", end_date="2038-02-02")
    client.raise_request_exception = False
    assert client.post("/api/bookings", payload, format="json").status_code == 500
    assert BookingRecord.objects.count() == 1
    assert OutboxRecord.objects.count() == 1
    assert AuditRecord.objects.count() == 1
