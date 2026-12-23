from django.db import migrations

QUESTION = 'Can I review a place I have not visited?'
OLD_START = 'You can, but please do not.'
ANSWER = ('No. You can review a place once a visit there is done. Each person can leave '
          'one review per property, and you cannot review your own listing.')


def correct_answer(apps, schema_editor):
    """The seeded answer contradicted the review rule. An answer the team rewrote is left alone."""
    apps.get_model('basic', 'Faq').objects.filter(
        question=QUESTION, answer__startswith=OLD_START).update(answer=ANSWER)


class Migration(migrations.Migration):
    dependencies = [('basic', '0001_initial')]
    operations = [migrations.RunPython(correct_answer, migrations.RunPython.noop)]
