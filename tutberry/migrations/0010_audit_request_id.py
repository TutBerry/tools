from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tutberry", "0009_audit_log")]
    operations = [
        migrations.AddField(
            model_name="auditrecord", name="request_id",
            field=models.CharField(blank=True, default="", max_length=128),
        ),
    ]
