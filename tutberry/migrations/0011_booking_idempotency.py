from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tutberry", "0010_audit_request_id")]
    operations = [
        migrations.CreateModel(
            name="BookingIdempotencyRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("tenant_id", models.UUIDField()),
                ("key", models.UUIDField()),
                ("fingerprint", models.CharField(max_length=64)),
                ("response", models.JSONField(default=dict)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("tenant_id", "key"), name="booking_idempotency_tenant_key")]},
        ),
    ]
