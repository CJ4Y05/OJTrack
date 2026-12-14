"""Adds the 4 student requirements. They are part of the system, not sample data:
the AI classifier is trained on these types (plus "Other")."""
from django.db import migrations

REQUIREMENTS = [
    ('cv', 'CV', 'Name, contact details, education'),
    ('weekly', 'Weekly Report with DTR',
     'Two files. Weekly Report: name, week covered, tasks. DTR: name, dates and times, supervisor signature field'),
    ('final', 'Final Report', 'Name, title page, date'),
    ('coc', 'Certificate of Completion', 'Name, hours rendered, signature field'),
]


def add(apps, schema_editor):
    Requirement = apps.get_model('core', 'Requirement')
    for order, (slug, name, checks) in enumerate(REQUIREMENTS):
        Requirement.objects.get_or_create(slug=slug, defaults={'name': name, 'checks': checks, 'order': order})


def remove(apps, schema_editor):
    apps.get_model('core', 'Requirement').objects.filter(slug__in=[r[0] for r in REQUIREMENTS]).delete()


class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]
    operations = [migrations.RunPython(add, remove)]
