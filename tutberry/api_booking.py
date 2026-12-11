"""Authenticated booking endpoint using server-side listing prices."""
import hashlib
import uuid

from django.db import transaction
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from tutberry.adapters.sql_booking import SqlBookingRepository
from tutberry.api_errors import problem
from tutberry.domain.booking import BookingError, DatesUnavailable
from tutberry.metrics import BOOKING_REJECTIONS
from tutberry.models import (
    AuditRecord,
    BookingIdempotencyRecord,
    ListingAvailabilityRecord,
    ListingRecord,
)
from tutberry.rate_limit import allow_booking
from tutberry.services.after_commit import BookingEventNotifier
from tutberry.services.booking_service import BookingRequest, BookingService
from tutberry.services.outbox import OutboxEventBus


class CreateBookingSerializer(serializers.Serializer):
    listing_id = serializers.UUIDField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()


class UuidGenerator:
    def new_id(self):
        return uuid.uuid4()


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_booking(request):
    allowed, remaining, reset = allow_booking(request.user.pk)
    if not allowed:
        return Response({"detail": "Too many requests"}, status=429, headers={"Retry-After": str(max(1, reset)), "RateLimit-Limit": "20", "RateLimit-Remaining": str(remaining), "RateLimit-Reset": str(reset)})
    if not isinstance(request.data, dict) or set(request.data) - {"listing_id", "start_date", "end_date"}:
        return Response({"detail": "Unexpected input fields"}, status=400)
    data = CreateBookingSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    values = data.validated_data
    tenant_id = uuid.uuid5(uuid.NAMESPACE_URL, f"tutberry:user:{request.user.pk}")
    raw_key = request.headers.get("Idempotency-Key")
    key = None
    if raw_key is not None:
        try:
            key = uuid.UUID(raw_key)
        except ValueError:
            return Response(problem(400, "Bad Request", "Invalid Idempotency-Key", problem_type="urn:tutberry:problem:invalid-idempotency-key"), status=400)
    fingerprint = hashlib.sha256(f'{values["listing_id"]}:{values["start_date"]}:{values["end_date"]}'.encode()).hexdigest()
    with transaction.atomic():
        record = None
        if key is not None:
            record, created = BookingIdempotencyRecord.objects.get_or_create(tenant_id=tenant_id, key=key, defaults={"fingerprint": fingerprint})
            record = BookingIdempotencyRecord.objects.select_for_update().get(pk=record.pk)
            if record.fingerprint != fingerprint:
                return Response(problem(409, "Conflict", "Idempotency key already used for different input", problem_type="urn:tutberry:problem:idempotency-conflict"), status=409)
            if not created and record.response:
                return Response(record.response, status=200)
        try:
            listing = ListingRecord.objects.select_for_update().get(
                id=values["listing_id"], status="active"
            )
        except ListingRecord.DoesNotExist:
            BOOKING_REJECTIONS.labels("listing_missing").inc()
            return Response(problem(404, "Not Found", "Active listing not found", problem_type="urn:tutberry:problem:listing-not-found"), status=404, content_type="application/problem+json")

        if listing.owner_id == tenant_id:
            BOOKING_REJECTIONS.labels("own_listing").inc()
            return Response(problem(403, "Forbidden", "Cannot book your own listing", problem_type="urn:tutberry:problem:own-listing"), status=403, content_type="application/problem+json")
        # The listing row is locked for this transaction. Owner-side calendar
        # writes must take the same lock to serialize changes with bookings.
        blocked = ListingAvailabilityRecord.objects.filter(
            listing=listing,
            is_blocked=True,
            start_date__lte=values["end_date"],
            end_date__gte=values["start_date"],
        ).exists()
        if blocked:
            BOOKING_REJECTIONS.labels("blocked_dates").inc()
            return Response(
                problem(409, "Conflict", "Selected dates are blocked by the owner", problem_type="urn:tutberry:problem:dates-blocked"),
                status=409,
                content_type="application/problem+json",
            )
        service = BookingService(SqlBookingRepository(), UuidGenerator(), BookingEventNotifier(OutboxEventBus()))
        try:
            booking = service.create(
                BookingRequest(
                    listing_id=listing.id,
                    tenant_id=tenant_id,
                    start_date=values["start_date"],
                    end_date=values["end_date"],
                    daily_rate=listing.daily_rate,
                    deposit=listing.deposit,
                )
            )
        except DatesUnavailable as exc:
            BOOKING_REJECTIONS.labels("unavailable").inc()
            return Response(
                problem(409, "Conflict", str(exc), problem_type="urn:tutberry:problem:dates-unavailable"),
                status=409, content_type="application/problem+json",
            )
        except BookingError as exc:
            BOOKING_REJECTIONS.labels("invalid_booking").inc()
            return Response(
                problem(400, "Bad Request", str(exc), problem_type="urn:tutberry:problem:invalid-booking"),
                status=400, content_type="application/problem+json",
            )

        AuditRecord.objects.create(actor_id=tenant_id, object_id=booking.id, action="booking.created", request_id=getattr(request, "request_id", ""))

        result = {"id": str(booking.id), "status": booking.status.value, "rent": str(booking.price.rent), "deposit": str(booking.price.deposit), "total": str(booking.price.total), "listing_title": listing.title}
        if record is not None:
            record.response = result
            record.save(update_fields=["response"])
    return Response(result, status=status.HTTP_201_CREATED)
