# ruff: noqa: RUF012
import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
        ("attempts", "0001_initial"),
        ("grading", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Evidence",
            fields=[
                (
                    "item",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        serialize=False,
                        to="attempts.attemptitem",
                    ),
                ),
                ("credit", models.PositiveSmallIntegerField()),
                ("confidence", models.PositiveSmallIntegerField(null=True)),
                ("observed_at", models.DateTimeField(db_index=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("credit__in", [0, 20, 50, 75, 100])),
                        name="evidence_allowed_credit",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="XPEvent",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("origin", models.CharField(max_length=16)),
                ("rule", models.CharField(max_length=32)),
                ("source", models.UUIDField()),
                ("version", models.PositiveSmallIntegerField(default=1)),
                ("delta", models.PositiveSmallIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, to="accounts.organization"
                    ),
                ),
                (
                    "result",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="awards",
                        to="grading.result",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["user", "organization", "origin", "-created_at"], name="xp_history"
                    )
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("user", "organization", "origin", "rule", "source"),
                        name="award_once_per_source",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("delta__gt", 0)), name="xp_positive"
                    ),
                ],
            },
        ),
    ]
