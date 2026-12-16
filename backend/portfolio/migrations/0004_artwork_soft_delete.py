from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portfolio', '0003_seed_artfields'),
    ]

    operations = [
        migrations.AddField(
            model_name='artwork',
            name='deleted_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='artwork',
            name='deletion_reason',
            field=models.TextField(blank=True),
        ),
    ]
