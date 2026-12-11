"""Tenant-scoped read and cancellation operations."""
import uuid

from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from tutberry.api_errors import problem
from tutberry.domain.booking import (
    Booking,
    BookingError,
    BookingPrice,
    BookingStatus,
    RentalPeriod,
)
from tutberry.domain.events import BookingCancelled
from tutberry.models import AuditRecord, BookingRecord
from tutberry.services.outbox import OutboxEventBus


def tenant(request):
    return uuid.uuid5(uuid.NAMESPACE_URL, f"tutberry:user:{request.user.pk}")


def serialize(row):
    return {"id": str(row.id), "listing_id": str(row.listing_id), "listing_title": row.listing.title,
            "start_date": row.start_date.isoformat(), "end_date": row.end_date.isoformat(),
            "status": row.status, "rent": str(row.rent), "deposit": str(row.deposit),
            "total": str(row.rent + row.deposit)}


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_bookings(request):
    rows = BookingRecord.objects.filter(tenant_id=tenant(request)).select_related("listing").order_by("-start_date", "id")[:100]
    return Response({"items": [serialize(row) for row in rows]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cancel_booking(request, booking_id):
    reason = request.data.get("reason") if isinstance(request.data, dict) else None
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        return Response(problem(400, "Bad Request", "Cancellation reason is required", errors={"reason": ["Enter a reason (1–500 characters)"]}, problem_type="urn:tutberry:problem:invalid-reason"), status=400, content_type="application/problem+json")
    with transaction.atomic():
        row = BookingRecord.objects.select_for_update().filter(id=booking_id, tenant_id=tenant(request)).first()
        if row is None:
            return Response(problem(404, "Not Found", "Booking not found"), status=404)
        try:
            aggregate = Booking(row.id, row.listing_id, row.tenant_id, RentalPeriod(row.start_date, row.end_date),
                                BookingPrice(row.rent, row.deposit), BookingStatus(row.status)).cancel(reason)
        except (BookingError, ValueError):
            return Response(problem(409, "Conflict", "Booking cannot be cancelled", problem_type="urn:tutberry:problem:cannot-cancel"), status=409, content_type="application/problem+json")
        row.status = aggregate.status.value
        row.cancellation_reason = aggregate.cancellation_reason
        row.save(update_fields=["status", "cancellation_reason"])
        AuditRecord.objects.create(actor_id=row.tenant_id, object_id=row.id, action="booking.cancelled", request_id=getattr(request, "request_id", ""))
        OutboxEventBus().publish(BookingCancelled(booking_id=row.id, listing_id=row.listing_id, tenant_id=row.tenant_id,
                                                 start_date=row.start_date, end_date=row.end_date))
        return Response(serialize(row))
