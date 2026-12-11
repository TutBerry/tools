#!/usr/bin/env bash
set -euo pipefail
stamp() { date -u +%FT%TZ; }
for i in {1..90}; do
  if curl -fsS http://localhost:8080/health >/dev/null && curl -fsS http://localhost:9090/-/ready >/dev/null; then break; fi
  sleep 2
done
curl -fsS http://localhost:8080/health
incident_password=$(openssl rand -hex 24)
echo "::add-mask::$incident_password"
listing=$(docker compose exec -T -e INCIDENT_PASSWORD="$incident_password" api python manage.py shell -c "import os; from django.contrib.auth.models import User; from tutberry.models import ListingRecord; from uuid import uuid4; User.objects.create_user(username='incident',password=os.environ['INCIDENT_PASSWORD'],email='incident@example.test'); print(ListingRecord.objects.create(owner_id=uuid4(),title='Incident drill',daily_rate=500,deposit=100,status='active').id)" | tail -1)
docker compose stop worker
echo "outage_start $(stamp)"
read_status=$(curl -sS -o /dev/null -w '%{http_code}' 'http://localhost:8080/api/listings?start_date=2035-01-01&end_date=2035-01-02')
test "$read_status" = 200
echo "incident_read_status $read_status"
write_status=$(curl -sS -o incident-booking.json -w '%{http_code}' -u "incident:$incident_password" -H 'Content-Type: application/json' -d "{\"listing_id\":\"$listing\",\"start_date\":\"2035-01-01\",\"end_date\":\"2035-01-02\"}" http://localhost:8080/api/bookings)
test "$write_status" = 201
echo "incident_write_status $write_status"
booking=$(jq -er .id incident-booking.json)
alert_count() {
  curl -fsSG http://localhost:9090/api/v1/query --data-urlencode 'query=ALERTS{alertname="OutboxDelayed",alertstate="firing"}' | jq '.data.result | length'
}
for i in {1..80}; do
  if [[ $(alert_count) -gt 0 ]]; then break; fi
  sleep 5
done
[[ $(alert_count) -gt 0 ]]
echo "alert_detected $(stamp)"
docker compose start worker
echo "worker_restart $(stamp)"
for i in {1..60}; do
  if curl -fsS http://localhost:8080/metrics | grep -q '^outbox_pending 0.0$'; then break; fi
  sleep 3
done
curl -fsS http://localhost:8080/metrics | grep '^outbox_pending 0.0$'
echo "outbox_drained $(stamp)"
docker compose exec -T -e INCIDENT_BOOKING="$booking" api python manage.py shell -c "import os,json; from tutberry.models import OutboxRecord; rows=list(OutboxRecord.objects.filter(payload__booking_id=os.environ['INCIDENT_BOOKING'])); assert rows and all(r.published_at for r in rows); delays=[(r.published_at-r.created_at).total_seconds() for r in rows]; print(json.dumps({'events':len(rows),'late_events':sum(x>60 for x in delays),'max_delay_seconds':max(delays)}))" | tail -1 | tee incident-impact.json
jq -e '.events > 0 and .late_events > 0' incident-impact.json
for i in {1..30}; do
  if curl -fsS http://localhost:8025/api/v1/messages | jq -e 'any(.messages[]?; any(.To[]?; .Address == "incident@example.test"))' >/dev/null; then break; fi
  sleep 2
done
curl -fsS http://localhost:8025/api/v1/messages | jq -e 'any(.messages[]?; any(.To[]?; .Address == "incident@example.test"))'
echo "notification_received $(stamp)"
for i in {1..30}; do
  if [[ $(alert_count) -eq 0 ]]; then break; fi
  sleep 5
done
[[ $(alert_count) -eq 0 ]]
echo "alert_cleared $(stamp)"
