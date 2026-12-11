import uuid

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from tutberry.models import AuditRecord, BookingRecord, ListingRecord, OutboxRecord


@pytest.mark.django_db
def test_idempotent_booking_and_tenant_cancellation():
    client = APIClient()
    user = User.objects.create_user(username="lab08-tenant")
    other = User.objects.create_user(username="lab08-other")
    client.force_authenticate(user=user)
    listing = ListingRecord.objects.create(owner_id=uuid.uuid4(), title="Drill", daily_rate=100, deposit=50, status="active")
    payload = {"listing_id": str(listing.id), "start_date": "2038-01-01", "end_date": "2038-01-02"}
    key = str(uuid.uuid4())
    first = client.post("/api/bookings", payload, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert first.status_code == 201
    second = client.post("/api/bookings", payload, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert second.status_code == 200
    assert first.json() == second.json()
    assert BookingRecord.objects.count() == 1
    assert OutboxRecord.objects.count() == 1
    booking = first.json()["id"]
    assert client.get("/api/my-bookings").json()["items"][0]["id"] == booking
    client.force_authenticate(user=other)
    assert client.get("/api/my-bookings").json()["items"] == []
    path = f"/api/bookings/{booking}/cancellation"
    assert client.post(path, {"reason": "changed plans"}, format="json").status_code == 404
    client.force_authenticate(user=user)
    assert client.post(path, {"reason": "changed plans"}, format="json").json()["status"] == "cancelled"
    assert client.post(path, {"reason": "changed plans"}, format="json").status_code == 409
    assert AuditRecord.objects.filter(action="booking.cancelled").count() == 1
    assert OutboxRecord.objects.count() == 2
