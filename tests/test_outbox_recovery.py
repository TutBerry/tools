import json
from unittest.mock import Mock

import pika
import pytest

from tutberry.models import OutboxRecord
from tutberry.workers.outbox_relay import relay_one


@pytest.mark.django_db
def test_outbox_retains_event_after_broker_failure_and_retries():
    row = OutboxRecord.objects.create(
        event_id="lab07-recovery-event",
        routing_key="booking.created",
        payload={"booking_id": "test-booking"},
        headers={"event_type": "BookingCreated"},
    )
    channel = Mock()
    channel.basic_publish.side_effect = pika.exceptions.AMQPConnectionError("broker unavailable")

    with pytest.raises(pika.exceptions.AMQPConnectionError):
        relay_one(channel)

    row.refresh_from_db()
    assert row.published_at is None
    assert row.payload == {"booking_id": "test-booking"}

    channel.basic_publish.side_effect = None
    assert relay_one(channel) is True
    row.refresh_from_db()
    assert row.published_at is not None
    sent = channel.basic_publish.call_args.kwargs
    assert sent["properties"].message_id == row.event_id
    assert sent["properties"].delivery_mode == 2
    assert json.loads(sent["body"]) == row.payload
    assert sent["mandatory"] is True
    assert relay_one(channel) is False
    assert channel.basic_publish.call_count == 2


@pytest.mark.django_db
def test_outbox_sli_counts_only_eligible_events_and_timely_publications():
    from datetime import timedelta

    from django.test import RequestFactory
    from django.utils import timezone
    from prometheus_client.parser import text_string_to_metric_families

    from tutberry.metrics import metrics

    now = timezone.now()
    for name, age, delay in [
        ("timely", timedelta(minutes=5), timedelta(seconds=30)),
        ("late", timedelta(minutes=5), timedelta(seconds=90)),
        ("pending", timedelta(minutes=5), None),
        ("too-new", timedelta(seconds=10), None),
        ("too-old", timedelta(days=31), timedelta(seconds=10)),
    ]:
        created = now - age
        row = OutboxRecord.objects.create(
            event_id=name, routing_key="booking.created", payload={},
            published_at=created + delay if delay is not None else None,
        )
        OutboxRecord.objects.filter(pk=row.pk).update(created_at=created)

    response = metrics(RequestFactory().get("/metrics"))
    samples = {
        sample.name: sample.value
        for family in text_string_to_metric_families(response.content.decode())
        for sample in family.samples
        if not sample.labels
    }
    assert samples["outbox_sli_eligible"] == 3
    assert samples["outbox_sli_timely"] == 1
    assert samples["outbox_pending"] == 2
