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
