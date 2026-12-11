"""Characterisation of the booking contract before refactoring."""
import uuid
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from tutberry.metrics import BOOKING_REJECTIONS
from tutberry.models import AuditRecord, BookingRecord, ListingRecord, OutboxRecord


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("scenario", "expected_status", "expected_type", "metric"),
    [
        ("overlap", 409, "dates-unavailable", "unavailable"),
        ("reversed", 400, "invalid-booking", "invalid_booking"),
        ("own", 403, "own-listing", "own_listing"),
        ("missing", 404, "listing-not-found", "listing_missing"),
    ],
)
def test_booking_rejection_contract(scenario, expected_status, expected_type, metric):
    user = User.objects.create_user(username="characterisation-tenant")
    tenant = uuid.uuid5(uuid.NAMESPACE_URL, f"tutberry:user:{user.pk}")
    listing = ListingRecord.objects.create(
        owner_id=tenant if scenario == "own" else uuid.uuid4(),
        title="Drill", daily_rate=Decimal("100"), deposit=Decimal("50"),
        status="active",
    )
    client = APIClient()
    client.force_authenticate(user=user)
    data = {"listing_id": str(listing.id), "start_date": "2039-08-01",
            "end_date": "2039-08-02"}
    if scenario == "overlap":
        assert client.post("/api/bookings", data, format="json").status_code == 201
    elif scenario == "reversed":
        data["end_date"] = "2039-07-31"
    elif scenario == "missing":
        data["listing_id"] = str(uuid.uuid4())
    before = (
        BookingRecord.objects.count(),
        AuditRecord.objects.count(),
        OutboxRecord.objects.count(),
    )
    count = BOOKING_REJECTIONS.labels(metric)._value.get()
    response = client.post("/api/bookings", data, format="json")
    assert response.status_code == expected_status
    assert response.json()["status"] == expected_status
    assert response.json()["type"] == "urn:tutberry:problem:" + expected_type
    assert response["Content-Type"].startswith("application/problem+json")
    assert BOOKING_REJECTIONS.labels(metric)._value.get() == count + 1
    assert before == (
        BookingRecord.objects.count(),
        AuditRecord.objects.count(),
        OutboxRecord.objects.count(),
    )


@pytest.mark.django_db
def test_success_and_replay_contract():
    user = User.objects.create_user(username="characterisation-replay")
    listing = ListingRecord.objects.create(
        owner_id=uuid.uuid4(), title="Drill", daily_rate=Decimal("100"),
        deposit=Decimal("50"), status="active",
    )
    client = APIClient()
    client.force_authenticate(user=user)
    data = {"listing_id": str(listing.id), "start_date": "2039-09-01",
            "end_date": "2039-09-02"}
    key = str(uuid.uuid4())
    first = client.post("/api/bookings", data, format="json", HTTP_IDEMPOTENCY_KEY=key)
    replay = client.post("/api/bookings", data, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert first.status_code == 201
    assert replay.status_code == 200
    assert first.json() == replay.json()
    assert first.json()["total"] == "250.00"
    assert first.json()["listing_title"] == "Drill"
    assert BookingRecord.objects.count() == 1
    assert AuditRecord.objects.filter(action="booking.created").count() == 1
    assert OutboxRecord.objects.count() == 1
