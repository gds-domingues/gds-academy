# ruff: noqa: RUF012
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("grading", "0001_initial"),
        ("learning", "0001_initial"),
        ("rewards", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="xpevent",
            name="reading",
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.CASCADE, to="learning.reading"
            ),
        ),
        migrations.AlterField(
            model_name="xpevent",
            name="result",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="awards",
                to="grading.result",
            ),
        ),
        migrations.AddConstraint(
            model_name="xpevent",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("reading__isnull", True), ("result__isnull", False)),
                    models.Q(("reading__isnull", False), ("result__isnull", True)),
                    _connector="OR",
                ),
                name="xp_action_source",
            ),
        ),
    ]
