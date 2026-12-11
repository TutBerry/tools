"""HTTP classification does not depend on the wording of a domain exception."""
import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from tutberry.domain.booking import BookingError, DatesUnavailable
from tutberry.models import ListingRecord


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("error", "status"),
    [(DatesUnavailable("Calendar conflict"), 409), (BookingError("unavailable setting"), 400)],
)
def test_error_classification_is_independent_of_message(error, status):
    user = User.objects.create_user(username="typed-error")
    listing = ListingRecord.objects.create(
        owner_id=uuid.uuid4(), title="Drill", daily_rate=100, deposit=50, status="active",
    )
    client = APIClient()
    client.force_authenticate(user=user)
    with patch("tutberry.api_booking.BookingService.create", side_effect=error):
        response = client.post("/api/bookings", {
            "listing_id": str(listing.id), "start_date": "2039-10-01", "end_date": "2039-10-02",
        }, format="json")
    assert response.status_code == status
    assert response.json()["detail"] == str(error)
