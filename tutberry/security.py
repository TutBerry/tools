"""Redact credentials embedded in connection strings in Django diagnostic reports."""
import re

from django.views.debug import SafeExceptionReporterFilter


class TutBerryExceptionReporterFilter(SafeExceptionReporterFilter):
    hidden_settings = re.compile(
        r"API|TOKEN|KEY|SECRET|PASS|SIGNATURE|HTTP_COOKIE|DATABASE_URL|BROKER_URL|CACHE_URL|OTLP_ENDPOINT",
        flags=re.IGNORECASE,
    )
