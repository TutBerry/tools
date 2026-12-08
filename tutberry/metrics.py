"""Bounded HTTP metric labels."""
import logging
from hmac import compare_digest

from django.conf import settings
from django.db import DatabaseError
from django.http import HttpResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    Info,
    generate_latest,
)

logger = logging.getLogger(__name__)

BUILD = Info("tutberry_build", "Deployed application version")
BUILD.info({"version": settings.APP_VERSION})

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
DURATION = Histogram("http_request_duration_seconds", "HTTP duration", ["method", "route", "outcome"], buckets=(.005,.01,.025,.05,.1,.25,.3,.5,1,2,5,10))

def metrics(request):
    from datetime import timedelta

    from django.db.models import F
    from django.utils import timezone

    from tutberry.models import OutboxRecord
    from tutberry.secrets import reveal_secret

    token = reveal_secret(settings.METRICS_TOKEN)
    if settings.METRICS_REQUIRE_TOKEN or token:
        supplied = request.headers.get("Authorization", "")
        if not token or not compare_digest(supplied.encode(), f"Bearer {token}".encode()):
            return HttpResponse(status=403)
    try:
        pending = OutboxRecord.objects.filter(published_at__isnull=True)
        now = timezone.now()
        eligible = OutboxRecord.objects.filter(created_at__gte=now-timedelta(days=30), created_at__lte=now-timedelta(seconds=60))
        OUTBOX_SLI_TOTAL.set(eligible.count())
        OUTBOX_SLI_GOOD.set(eligible.filter(published_at__lte=F("created_at")+timedelta(seconds=60)).count())
        OUTBOX_PENDING.set(pending.count())
        oldest = pending.order_by("created_at").first()
        OUTBOX_AGE.set((timezone.now()-oldest.created_at).total_seconds() if oldest else 0)
    except DatabaseError:
        logger.exception("outbox_metrics_unavailable")
        OUTBOX_PENDING.set(float("nan"))
        OUTBOX_AGE.set(float("nan"))
        OUTBOX_SLI_TOTAL.set(float("nan"))
        OUTBOX_SLI_GOOD.set(float("nan"))
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)

OUTBOX_PENDING = Gauge("outbox_pending", "Unpublished events")
OUTBOX_AGE = Gauge("outbox_oldest_seconds", "Oldest unpublished event age")
READY = Gauge("service_ready", "Essential dependencies ready")

OUTBOX_SLI_TOTAL = Gauge("outbox_sli_eligible", "Events older than 60 seconds in rolling 30 day window")
OUTBOX_SLI_GOOD = Gauge("outbox_sli_timely", "Eligible events published within 60 seconds")

BOOKING_REJECTIONS = Counter("booking_rejections_total", "Domain booking rejections", ["reason"])
for reason in ("listing_missing", "own_listing", "blocked_dates", "unavailable", "invalid_booking"):
    BOOKING_REJECTIONS.labels(reason)
IN_FLIGHT = Gauge("http_requests_in_flight", "Requests currently being handled by this API process")
