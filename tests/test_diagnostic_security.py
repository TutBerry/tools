from django.views.debug import get_default_exception_reporter_filter


def test_diagnostic_settings_redact_connection_strings_and_credentials(settings):
    values = {
        "SECRET_KEY": "diagnostic-secret-marker",
        "DATABASE_URL": "postgresql://test:diagnostic-db-marker@localhost/db",
        "BROKER_URL": "amqp://test:diagnostic-broker-marker@localhost/",
        "CACHE_URL": "redis://:diagnostic-cache-marker@localhost/0",
        "METRICS_TOKEN": "diagnostic-token-marker",
    }
    for name, value in values.items():
        setattr(settings, name, value)
    reporter = get_default_exception_reporter_filter()
    safe = reporter.get_safe_settings()
    for name, value in values.items():
        assert safe[name] == reporter.cleansed_substitute
        assert value not in str(safe)
