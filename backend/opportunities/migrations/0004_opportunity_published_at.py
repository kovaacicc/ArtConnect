from django.db import migrations, models


def backfill_published_at(apps, schema_editor):
    # Postojeće objavljene prilike nemaju zapisan trenutak objave,
    # pa se kao približna vrijednost uzima trenutak stvaranja.
    Opportunity = apps.get_model("opportunities", "Opportunity")
    for opportunity in Opportunity.objects.exclude(status="preparation"):
        opportunity.published_at = opportunity.created_at
        opportunity.save(update_fields=["published_at"])


class Migration(migrations.Migration):

    dependencies = [
        ('opportunities', '0003_opportunity_soft_delete'),
    ]

    operations = [
        migrations.AddField(
            model_name='opportunity',
            name='published_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(backfill_published_at, migrations.RunPython.noop),
    ]
