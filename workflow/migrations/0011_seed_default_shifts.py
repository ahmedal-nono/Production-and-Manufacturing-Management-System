from django.db import migrations


DEFAULT_SHIFTS = [
    {
        'name': 'Day',
        'name_ar': 'الوردية الصباحية',
        'start_time': '06:00',
        'end_time': '14:00',
        'sequence': 1,
    },
    {
        'name': 'Evening',
        'name_ar': 'الوردية المسائية',
        'start_time': '14:00',
        'end_time': '22:00',
        'sequence': 2,
    },
    {
        'name': 'Night',
        'name_ar': 'الوردية الليلية',
        'start_time': '22:00',
        'end_time': '06:00',
        'sequence': 3,
    },
]


def seed_shifts(apps, schema_editor):
    """Create the plant's three standard shifts once, without overwriting edits."""
    Shift = apps.get_model('workflow', 'Shift')
    for shift in DEFAULT_SHIFTS:
        Shift.objects.get_or_create(name=shift['name'], defaults=shift)


def unseed_shifts(apps, schema_editor):
    Shift = apps.get_model('workflow', 'Shift')
    Shift.objects.filter(
        name__in=[shift['name'] for shift in DEFAULT_SHIFTS],
        production_logs__isnull=True,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('workflow', '0010_downtimeevent_productionlog_productionorderstage_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_shifts, unseed_shifts),
    ]
