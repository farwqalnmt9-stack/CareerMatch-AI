from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_analysis_ai_feedback"),
    ]

    operations = [
        migrations.AddField(
            model_name="analysis",
            name="fit_label",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
    ]
