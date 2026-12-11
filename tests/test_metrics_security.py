import pytest
from django.test import Client
from prometheus_client.parser import text_string_to_metric_families


@pytest.mark.django_db
def test_metrics_token_protection(settings):
    settings.METRICS_REQUIRE_TOKEN = True
    settings.METRICS_TOKEN = ""
    client = Client()
    assert client.get("/metrics").status_code == 403
    settings.METRICS_TOKEN = "test-scrape-credential"
    assert client.get("/metrics").status_code == 403
    assert client.get("/metrics", HTTP_AUTHORIZATION="Bearer incorrect").status_code == 403
    response = client.get("/metrics", HTTP_AUTHORIZATION="Bearer test-scrape-credential")
    assert response.status_code == 200
    assert b"test-scrape-credential" not in response.content


@pytest.mark.django_db
def test_unknown_paths_and_methods_do_not_expand_metric_labels(settings):
    settings.METRICS_REQUIRE_TOKEN = False
    settings.METRICS_TOKEN = ""
    client = Client()
    for number in range(20):
        client.generic("CUSTOM" + str(number), f"/unknown-test-path-{number}?user={number}")
    response = client.get("/metrics")
    assert response.status_code == 200
    samples = [
        sample for family in text_string_to_metric_families(response.content.decode())
        for sample in family.samples if sample.name == "http_requests_total"
    ]
    assert any(s.labels == {"method": "OTHER", "route": "unmatched", "status": "404"} for s in samples)
    assert not any("unknown-test-path" in str(s.labels) or "CUSTOM" in str(s.labels) for s in samples)
