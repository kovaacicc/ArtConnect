from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('opportunities', '0004_opportunity_published_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='application',
            name='info_request',
            field=models.TextField(blank=True),
        ),
    ]
