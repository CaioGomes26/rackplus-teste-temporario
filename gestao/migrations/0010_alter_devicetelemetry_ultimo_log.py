# Generated manually to align the model with the telemetry requirement.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('gestao', '0009_devicetelemetry_telemetrylog'),
    ]

    operations = [
        migrations.AlterField(
            model_name='devicetelemetry',
            name='ultimo_log',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
